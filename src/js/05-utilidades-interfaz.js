/* =====================================================================
   UTILIDADES DE INTERFAZ
   ===================================================================== */
const ICONO_HECHO = '<svg class="icono" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12l5 5 9-10"/></svg>';
const ICONO_AVISO = '<svg class="icono" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l10 18H2zM12 10v5M12 18h.01"/></svg>';
// Información (azul): un círculo con una «i». Cambia la forma y no solo el color, para no depender del color
const ICONO_INFO = '<svg class="icono" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5h.01"/></svg>';

// Recibe un selector CSS y devuelve el primer elemento que coincide (o null).
function buscar(selector, dentroDe = document) {
  return dentroDe.querySelector(selector);
}

// Recibe un selector CSS y devuelve todos los elementos que coinciden, como lista normal.
function buscarTodos(selector, dentroDe = document) {
  return [...dentroDe.querySelectorAll(selector)];
}

// Recibe un selector; lleva allí la pantalla y el foco (por ejemplo «Ir al balance» o la línea de estado de las fuentes).
function irA(selector) {
  const destino = buscar(selector);
  if (!destino) return;
  abrirTarjetaQueContiene(destino);  // Si está en una tarjeta plegada, se abre (37-tarjetas-plegables.js)
  destino.scrollIntoView({ block: 'start' });
  destino.focus({ preventScroll: true });
}

/* ----- «hoy a las 10:42 (hace 3 h)» al día ----- */
// Cada cuánto se ponen al día los «hace N min» de la página sin repintarla (ver actualizarMomentosRelativos)
const MS_ACTUALIZAR_MOMENTOS = MS_POR_MINUTO;

// Recibe un momento ISO; devuelve cuánto hace (describirMomentoRelativo) dentro de una etiqueta que lo recuerda,
// para que el reloj lo ponga al día cada minuto. Si no hay momento, ''.
function htmlMomentoRelativo(momento) {
  const texto = describirMomentoRelativo(momento);
  if (!texto) return '';
  return `<span class="momento-relativo" data-momento-relativo="${escaparHTML(momento)}">${escaparHTML(texto)}</span>`;
}

// Pone al día el texto de todos los «hace N min» de la pantalla. Solo cambia el texto (y solo si cambia): no repinta,
// así que ni el foco ni la posición de la página se mueven (I-02). La llama el reloj cada minuto.
function actualizarMomentosRelativos() {
  buscarTodos('[data-momento-relativo]').forEach((etiqueta) => {
    const texto = describirMomentoRelativo(etiqueta.dataset.momentoRelativo);
    if (texto && etiqueta.textContent !== texto) etiqueta.textContent = texto;
  });
}

// El reloj de los «hace N min» (se guarda para que las pruebas vean que está en marcha)
const relojMomentosRelativos = setInterval(actualizarMomentosRelativos, MS_ACTUALIZAR_MOMENTOS);

// Recibe un texto con elementos separados por comas («Tomate, pepino») y devuelve la lista limpia,
// sin vacíos ni repetidos (sin distinguir mayúsculas). Se usa para ingredientes y alias.
function separarPorComas(texto) {
  const elementos = [];
  for (const parte of String(texto).split(',')) {
    const limpio = parte.trim();
    if (limpio && !elementos.some((ya) => normalizarNombre(ya) === normalizarNombre(limpio))) elementos.push(limpio);
  }
  return elementos;
}

// Recibe un texto y lo devuelve seguro para meterlo en HTML
// (evita que un título con «<» o comillas rompa la página o inyecte código).
function escaparHTML(texto) {
  const equivalencias = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
  return String(texto ?? '').replace(/[&<>"']/g, (caracter) => equivalencias[caracter]);
}

const SEPARACION_AVISO_Y_CONTENIDO = 16;   // px de aire entre la última fila de la página y el aviso, cuando se desplaza hasta el final
let temporizadorNotificacion;
let duracionNotificacionActual = 0;   // Milisegundos que se ve el aviso actual; 0 = no se cierra solo (hasta la ×)
let alCerrarNotificacionActual = null;   // Qué hacer cuando el aviso actual se cierre sin pulsar su botón (o null)

// Muestra un aviso breve abajo de la pantalla; los lectores de pantalla lo leen (role="status").
// Recibe el texto, opcionalmente una acción { texto, alPulsar } que sale como botón (por ejemplo «Deshacer») y
// { atencion, segunLongitud, alCerrar }: atencion = hay fallos o avisos naranja (no se cierra solo); segunLongitud =
// dura según lo largo del texto (el resultado de «Sincronizar ahora»); alCerrar = función que se llama cuando este
// aviso se va sin que se haya pulsado su botón: se acaba su tiempo, se pulsa la × o lo sustituye otro aviso (M-08:
// ya no se puede deshacer). Si el aviso nuevo trae la MISMA función alCerrar, es el mismo aviso que vuelve a salir
// y no se llama. Siempre lleva una × para cerrarlo, y no se cierra solo mientras el ratón o el foco están encima.
function mostrarNotificacion(texto, accion = null, { atencion = false, segunLongitud = false, alCerrar = null } = {}) {
  const caja = buscar('#notificacion');
  const boton = buscar('#notificacion-accion');
  prepararNotificacion();
  const anterior = caja.hidden ? null : alCerrarNotificacionActual;
  alCerrarNotificacionActual = alCerrar;
  if (anterior && anterior !== alCerrar) avisarCierreNotificacion(anterior);
  buscar('#notificacion-texto').textContent = texto;
  boton.hidden = !accion;
  boton.textContent = accion ? accion.texto : '';
  // Al pulsar el botón, el aviso se cierra sin llamar a alCerrar (por ejemplo, «Deshacer» ya lo ha deshecho todo)
  boton.onclick = accion
    ? () => { alCerrarNotificacionActual = null; cerrarNotificacion(); accion.alPulsar(); }
    : null;
  caja.classList.toggle('notificacion-atencion', atencion);
  caja.hidden = false;
  medirNotificacion();
  duracionNotificacionActual = atencion ? 0 : duracionNotificacion(Boolean(accion), segunLongitud ? texto : '');
  programarCierreNotificacion();
}

// Recibe si la notificación lleva botón («Deshacer») y, si debe durar según su longitud, el texto; devuelve cuántos
// milisegundos se ve (la de «Deshacer», lo de Ajustes; la del resultado, como mínimo el doble y el tiempo de leerla).
function duracionNotificacion(conAccion, texto = '') {
  const base = conAccion ? valorAjuste('segundosDeshacer') * MS_POR_SEGUNDO : DURACION_NOTIFICACION_MS;
  return texto ? Math.max(base, DURACION_MINIMA_RESULTADO_MS, texto.length * MS_POR_CARACTER_AVISO) : base;
}

// Dice si el aviso que se ve se cerrará solo (false si no hay aviso o si espera a la ×).
function notificacionSeCierraSola() {
  return !buscar('#notificacion').hidden && duracionNotificacionActual > 0;
}

// Dice si el aparato tiene un puntero con hover real. En móvil el :hover se queda pegado tras un toque y el aviso
// no se cerraría nunca, así que allí no se cuenta.
function aparatoConHover() {
  return window.matchMedia('(hover: hover)').matches;
}

// Pone en marcha (otra vez, entera) la cuenta atrás del aviso, salvo si espera a la × o tiene el ratón o el foco encima.
function programarCierreNotificacion() {
  const caja = buscar('#notificacion');
  clearTimeout(temporizadorNotificacion);
  if (caja.hidden || !duracionNotificacionActual || (aparatoConHover() && caja.matches(':hover')) || caja.contains(document.activeElement)) return;
  temporizadorNotificacion = setTimeout(() => cerrarNotificacion(), duracionNotificacionActual);
}

// Cierra el aviso. Si el foco estaba dentro (en la × o en «Deshacer»), lo lleva al contenido de la página para que no
// se pierda en un botón escondido. Si el aviso traía alCerrar, la llama (ver mostrarNotificacion).
function cerrarNotificacion() {
  const caja = buscar('#notificacion');
  clearTimeout(temporizadorNotificacion);
  const teniaElFoco = caja.contains(document.activeElement);
  const alCerrar = caja.hidden ? null : alCerrarNotificacionActual;
  alCerrarNotificacionActual = null;
  caja.hidden = true;
  medirNotificacion();
  if (teniaElFoco) buscar('#contenido').focus({ preventScroll: true });
  if (alCerrar) avisarCierreNotificacion(alCerrar);
}

// Deja en --alto-notificacion lo que mide el aviso más su aire (0 si no se ve): main lo suma a su relleno inferior para
// que, al desplazarse hasta el final, el aviso fijo no tape la última fila.
function medirNotificacion() {
  const caja = buscar('#notificacion');
  document.documentElement.style.setProperty('--alto-notificacion', `${caja.hidden ? 0 : caja.offsetHeight + SEPARACION_AVISO_Y_CONTENIDO}px`);
}

// Recibe la función alCerrar de un aviso que se acaba de ir y la llama. Un fallo dentro se apunta en la consola y no
// impide enseñar el aviso siguiente.
function avisarCierreNotificacion(alCerrar) {
  try {
    alCerrar();
  } catch (error) {
    console.error('Ha fallado lo que había que hacer al cerrarse el aviso.', error);
  }
}

// Engancha una sola vez la × y la pausa: con el ratón o el foco encima, el aviso no se cierra; al salir, la cuenta
// atrás vuelve a empezar entera (para que dé tiempo a terminar de leerlo).
function prepararNotificacion() {
  const caja = buscar('#notificacion');
  if (caja.dataset.preparada) return;
  caja.dataset.preparada = 'si';
  buscar('#notificacion-cerrar').addEventListener('click', () => cerrarNotificacion());
  // El aviso cambia de alto con el texto, el botón o el ancho de la pantalla (móvil): se vuelve a medir solo
  new ResizeObserver(medirNotificacion).observe(caja);
  const pausar = () => clearTimeout(temporizadorNotificacion);
  caja.addEventListener('mouseenter', () => { if (aparatoConHover()) pausar(); });
  caja.addEventListener('focusin', pausar);
  caja.addEventListener('mouseleave', () => programarCierreNotificacion());
  // Al salir el foco, document.activeElement aún no es el nuevo: se mira justo después
  caja.addEventListener('focusout', () => setTimeout(programarCierreNotificacion));
}

// Muestra un diálogo con varias opciones y devuelve el «valor» de la elegida, o null si se cancela.
// Recibe { titulo, texto, opciones: [{ valor, texto, primario }], textoCancelar, secciones }.
// «secciones» (opcional) son listas que se enseñan debajo del texto: [{ titulo, elementos: [textos] }].
// Siempre añade un botón de cancelar (por defecto «Cancelar»), que devuelve null.
// Es propio porque window.confirm no funciona dentro de un Artifact.
function preguntarOpciones({ titulo, texto, opciones, textoCancelar = 'Cancelar', secciones = [] }) {
  const dialogo = buscar('#dialogo');
  const botones = buscar('#dialogo-botones');
  buscar('#dialogo-titulo').textContent = titulo;
  buscar('#dialogo-texto').textContent = texto;
  buscar('#dialogo-detalle').innerHTML = htmlSeccionesDialogo(secciones);
  botones.innerHTML = `<button type="button" class="boton" data-indice="-1">${escaparHTML(textoCancelar)}</button>` +
    opciones.map((opcion, indice) =>
      `<button type="button" class="boton${opcion.primario ? ' boton-primario' : ''}" data-indice="${indice}">${escaparHTML(opcion.texto)}</button>`
    ).join('');

  // La promesa se resuelve cuando el diálogo se cierra (con un botón o con Escape)
  return new Promise((resolver) => {
    let valorElegido = null;
    botones.onclick = (evento) => {
      const boton = evento.target.closest('[data-indice]');
      if (!boton) return;
      const indice = Number(boton.dataset.indice);
      valorElegido = indice < 0 ? null : opciones[indice].valor;
      dialogo.close();
    };
    dialogo.onclose = () => {
      botones.onclick = null;
      dialogo.onclose = null;
      resolver(valorElegido);
    };
    dialogo.showModal();
    buscar('[data-indice="-1"]', botones).focus();  // Cancelar es lo más seguro
  });
}

// Recibe las secciones del diálogo y devuelve su HTML: un título y una lista por sección («Ninguno» si está vacía).
function htmlSeccionesDialogo(secciones) {
  return secciones.map(({ titulo, elementos }) => `
    <h3>${escaparHTML(titulo)} (${elementos.length})</h3>
    ${elementos.length
      ? `<ul>${elementos.map((elemento) => `<li>${escaparHTML(elemento)}</li>`).join('')}</ul>`
      : '<p class="apagado">Ninguno.</p>'}`).join('');
}

// Pide confirmación con un solo botón de aceptar. Devuelve true o false.
async function pedirConfirmacion({ titulo, texto, aceptar = 'Aceptar' }) {
  const respuesta = await preguntarOpciones({ titulo, texto, opciones: [{ valor: true, texto: aceptar, primario: true }] });
  return respuesta === true;
}

// Como pedirConfirmacion, pero con secciones (títulos con su lista) debajo del texto. Devuelve true o false.
async function pedirConfirmacionConLista({ titulo, texto, aceptar = 'Aceptar', secciones = [] }) {
  const respuesta = await preguntarOpciones({ titulo, texto, secciones, opciones: [{ valor: true, texto: aceptar, primario: true }] });
  return respuesta === true;
}

// Descarga un fichero con el nombre, contenido (texto) y tipo MIME indicados, y { esperarRespuesta } (opcional).
// Devuelve true si se ha guardado y false si el usuario ha dicho que no (solo ocurre en claude.ai); con
// esperarRespuesta, lo que ella devuelva (la copia: también «sin respuesta» a los 3 minutos).
async function descargarFichero(nombre, contenido, tipo, { esperarRespuesta = (respuesta) => respuesta } = {}) {
  // En claude.ai las descargas normales están bloqueadas: se usa la capacidad «downloads», que pide confirmación.
  // esperarRespuesta recibe la promesa de esa respuesta; por defecto se espera sin más (la copia pone barra y límite).
  const pedida = await pedirConfirmacionDeDescarga(nombre, contenido);
  if (pedida) return esperarRespuesta(pedida.respuesta);
  // Un Blob es un «fichero en memoria»; createObjectURL le da una dirección temporal para descargarlo
  const blob = new Blob([contenido], { type: tipo });
  const direccion = URL.createObjectURL(blob);
  const enlace = document.createElement('a');
  enlace.href = direccion;
  enlace.download = nombre;
  document.body.append(enlace);
  enlace.click();
  enlace.remove();
  setTimeout(() => URL.revokeObjectURL(direccion), ESPERA_LIBERAR_DESCARGA_MS);
  return true;
}

// Recibe los tipos de fichero aceptados (por ejemplo '.md') y pide un fichero al usuario.
// Devuelve { nombre, texto } o null si no elige ninguno.
function pedirFicheroTexto(aceptados) {
  const entrada = buscar('#entrada-fichero');
  entrada.accept = aceptados;
  entrada.value = '';  // Permite volver a elegir el mismo fichero
  return new Promise((resolver) => {
    entrada.onchange = async () => {
      const fichero = entrada.files[0];
      resolver(fichero ? { nombre: fichero.name, texto: await fichero.text() } : null);
    };
    entrada.click();
  });
}

// Pide al usuario un fichero .json y devuelve su contenido ya convertido en objeto (o null si no elige).
async function pedirFicheroJSON() {
  const fichero = await pedirFicheroTexto('.json,application/json');
  if (!fichero) return null;
  try {
    return JSON.parse(fichero.texto);
  } catch {
    throw new Error('El fichero no es un JSON válido.');
  }
}

/* ----- Textos, nombres y portapapeles (los usan varias secciones) ----- */

// Recibe un nombre y lo devuelve preparado para comparar («  Lentejas » y «lentejas» son iguales).
function normalizarNombre(nombre) {
  return String(nombre).trim().toLocaleLowerCase('es');
}

// Recibe una lista de objetos con «nombre» y la devuelve ordenada alfabéticamente (sin cambiar la original).
function ordenarPorNombre(lista) {
  return [...lista].sort((a, b) => a.nombre.localeCompare(b.nombre, 'es'));
}

// Recibe un número y las dos formas de la palabra; devuelve «1 creado» o «3 creados».
function contarConPalabra(numero, singular, plural) {
  return `${numero} ${numero === 1 ? singular : plural}`;
}

// Recibe un texto y lo copia al portapapeles. Devuelve true si se pudo.
async function copiarAlPortapapeles(texto) {
  try {
    await navigator.clipboard.writeText(texto);
    return true;
  } catch {
    // Algunos navegadores (o un Artifact) bloquean el método moderno: se prueba el antiguo,
    // que copia lo seleccionado en un cuadro de texto invisible
  }
  const caja = document.createElement('textarea');
  caja.value = texto;
  caja.setAttribute('readonly', '');
  caja.className = 'solo-lector';
  document.body.append(caja);
  caja.select();
  let copiado = false;
  try { copiado = document.execCommand('copy'); } catch { copiado = false; }
  caja.remove();
  return copiado;
}

/* =====================================================================
   REGISTRO DE ACCIONES, FORMULARIOS, CAMBIOS, ENTRADAS Y TECLAS
   Cada fichero registra los suyos al final (así una página nueva no
   obliga a tocar las demás). 99-arranque.js escucha los eventos y
   busca aquí qué hacer.
   ===================================================================== */

// Botones con data-accion="…" → función que recibe el botón pulsado
const ACCIONES = {};
// Formularios (por su id o su data-formulario) → función que recibe el formulario
const FORMULARIOS = {};
// Casillas y desplegables que hacen algo al cambiar: [{ selector, alCambiar(elemento) }]
const CAMBIOS = [];
// Campos que hacen algo con cada letra que se escribe (el evento «input», no «change», que llega al salir del campo):
// [{ selector, alEscribir(campo) }]. Por ejemplo, un buscador que filtra mientras escribes.
const ENTRADAS = [];
// Elementos que hacen algo con una tecla (además de lo que ya hace el navegador): [{ selector, alPulsar(elemento, evento) }].
// Por ejemplo, las flechas entre las columnas de una gráfica con detalle (13-paginas.js).
const TECLAS = [];

// Recibe un registro (ACCIONES o FORMULARIOS) y un objeto nombre → función; los añade.
// Avisa en la consola si un nombre ya estaba, porque la segunda función taparía a la primera.
function registrarEn(registro, nuevas) {
  for (const [nombre, funcion] of Object.entries(nuevas)) {
    if (registro[nombre]) console.error(`«${nombre}» ya estaba registrado.`);
    registro[nombre] = funcion;
  }
}

// Recibe un objeto data-accion → función y lo añade a las acciones.
function registrarAcciones(acciones) {
  registrarEn(ACCIONES, acciones);
}

// Recibe un objeto id (o data-formulario) → función y lo añade a los formularios.
function registrarFormularios(formularios) {
  registrarEn(FORMULARIOS, formularios);
}

// Recibe un selector CSS y la función que se llama cuando cambia un elemento que lo cumple.
function registrarCambio(selector, alCambiar) {
  CAMBIOS.push({ selector, alCambiar });
}

// Recibe un selector CSS y la función que se llama con cada letra escrita en un campo que lo cumple.
function registrarEntrada(selector, alEscribir) {
  ENTRADAS.push({ selector, alEscribir });
}

// Recibe un selector CSS y la función que se llama al pulsar una tecla con el foco en un elemento que lo cumple.
// La función recibe el elemento y el evento, y decide ella qué teclas atiende.
function registrarTecla(selector, alPulsar) {
  TECLAS.push({ selector, alPulsar });
}

// Campos y controles donde ← y → ya tienen otro significado (mover el cursor, elegir opción, cambiar de pestaña).
// Las casillas no están: en ellas las flechas no hacen nada y quien recorre las tareas con Tab debe poder cambiar de periodo
const SELECTOR_FLECHAS_PROPIAS = 'input:not([type="checkbox"]), textarea, select, [contenteditable]:not([contenteditable="false"]), [role="tab"]';

// Recibe el selector de un contenedor y dos funciones. Con ← llama a la primera y con → a la segunda (pasar de periodo:
// semana, mes…), solo si el foco está dentro del contenedor, sin modificadores y no en un campo ni en una pestaña.
// Si otra tecla registrada ya atendió el evento (preventDefault), no hace nada.
function registrarAtajoPeriodo(selectorContenedor, alAnterior, alSiguiente) {
  registrarTecla(`${selectorContenedor} *`, (elemento, evento) => {
    const funcion = { ArrowLeft: alAnterior, ArrowRight: alSiguiente }[evento.key];
    const conModificador = evento.ctrlKey || evento.altKey || evento.metaKey || evento.shiftKey;
    if (!funcion || conModificador || evento.defaultPrevented || elemento.closest(SELECTOR_FLECHAS_PROPIAS)) return;
    evento.preventDefault();
    funcion();
  });
}
