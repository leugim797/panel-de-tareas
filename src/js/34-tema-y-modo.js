/* =====================================================================
   TEMA Y MODO (9c)
   Dos ajustes de CADA dispositivo, como el tamaño del texto (32): se guardan
   en el localStorage de este navegador con leerPreferenciaDeDispositivo
   (claves «panel-dispositivo:tema» y «panel-dispositivo:modo»), nunca en el
   Store ni en la copia de seguridad.

   Cómo se aplican: siempre se ponen los dos atributos de <html>, data-tema y
   data-modo, y 01-base.css cambia los tokens de color según ellos. En modo
   Automático, data-modo es lo que dice el sistema (prefers-color-scheme) y se
   actualiza solo si el sistema cambia.
   ===================================================================== */

const TEMAS = [
  { id: 'moderno', nombre: 'Moderno' },
  { id: 'informatico', nombre: 'Informático' }
];
const TEMA_POR_DEFECTO = 'moderno';
const MODO_AUTOMATICO = 'automatico';
const MODOS = [
  { id: MODO_AUTOMATICO, nombre: 'Automático' },
  { id: 'claro', nombre: 'Claro' },
  { id: 'oscuro', nombre: 'Oscuro' }
];
const MODO_POR_DEFECTO = MODO_AUTOMATICO;
const PREFERENCIA_TEMA = 'tema';
const PREFERENCIA_MODO = 'modo';
const CONSULTA_SISTEMA_OSCURO = '(prefers-color-scheme: dark)';

let temaActual = TEMA_POR_DEFECTO;
let modoActual = MODO_POR_DEFECTO;

/* ----- Datos: leer y guardar en este navegador ----- */

// Recibe el nombre de la preferencia, la lista de opciones válidas y el valor por defecto; devuelve el guardado o el defecto.
function leerOpcionGuardada(nombre, opciones, porDefecto) {
  const guardado = leerPreferenciaDeDispositivo(nombre);
  return opciones.some((opcion) => opcion.id === guardado) ? guardado : porDefecto;
}

/* ----- Aplicar ----- */

// Devuelve 'oscuro' o 'claro' según lo que pide el sistema ahora.
function modoDelSistema() {
  return window.matchMedia(CONSULTA_SISTEMA_OSCURO).matches ? 'oscuro' : 'claro';
}

// Recibe el tema y el modo elegidos y pone los dos atributos de <html> (el Automático se resuelve aquí).
function aplicarTemaYModo(tema, modo) {
  temaActual = tema;
  modoActual = modo;
  document.documentElement.dataset.tema = tema;
  document.documentElement.dataset.modo = modo === MODO_AUTOMATICO ? modoDelSistema() : modo;
  const opcionTema = buscar(`input[name="tema"][value="${tema}"]`);
  if (opcionTema) opcionTema.checked = true;
  const opcionModo = buscar(`input[name="modo"][value="${modo}"]`);
  if (opcionModo) opcionModo.checked = true;
}

// Recibe el tema elegido: lo guarda, lo aplica y lo anuncia.
function elegirTema(tema) {
  guardarPreferenciaDeDispositivo(PREFERENCIA_TEMA, tema);
  aplicarTemaYModo(tema, modoActual);
  mostrarNotificacion(`Tema ${TEMAS.find((opcion) => opcion.id === tema).nombre}.`);
}

// Recibe el modo elegido: lo guarda, lo aplica y lo anuncia.
function elegirModo(modo) {
  guardarPreferenciaDeDispositivo(PREFERENCIA_MODO, modo);
  aplicarTemaYModo(temaActual, modo);
  mostrarNotificacion(`Modo ${MODOS.find((opcion) => opcion.id === modo).nombre.toLowerCase()}.`);
}

/* ----- Interfaz ----- */

// Recibe el título, el nombre del grupo de radios, las opciones y la elegida; devuelve un fieldset de botones-radio.
function htmlGrupoRadios(titulo, nombre, opciones, elegida) {
  const botones = opciones.map((opcion) => `
    <label><input type="radio" name="${nombre}" value="${opcion.id}" data-clave-foco="${nombre}-${opcion.id}"
      ${opcion.id === elegida ? 'checked' : ''}><span>${opcion.nombre}</span></label>`).join('');
  return `
    <fieldset class="grupo-opciones">
      <legend>${titulo}</legend>
      <div class="opciones-chip">${botones}</div>
    </fieldset>`;
}

// Devuelve la tarjeta de Ajustes · Este dispositivo con el tema y el modo.
function htmlTemaYModo() {
  return `
    <section class="tarjeta" aria-labelledby="titulo-tema-y-modo">
      <h2 id="titulo-tema-y-modo" tabindex="-1">Tema y modo</h2>
      ${htmlGrupoRadios('Tema', 'tema', TEMAS, temaActual)}
      ${htmlGrupoRadios('Modo', 'modo', MODOS, modoActual)}
      <p class="ayuda">«Automático» sigue al claro u oscuro de tu sistema y cambia con él. Se aplica al momento y solo en este dispositivo.</p>
    </section>`;
}

registrarCambio('input[name="tema"]', (opcion) => elegirTema(opcion.value));
registrarCambio('input[name="modo"]', (opcion) => elegirModo(opcion.value));
window.matchMedia(CONSULTA_SISTEMA_OSCURO).addEventListener('change', () => {
  if (modoActual === MODO_AUTOMATICO) aplicarTemaYModo(temaActual, modoActual);
});

// Se aplica en cuanto se carga el código, antes de pintar las páginas, para que no parpadee
aplicarTemaYModo(leerOpcionGuardada(PREFERENCIA_TEMA, TEMAS, TEMA_POR_DEFECTO), leerOpcionGuardada(PREFERENCIA_MODO, MODOS, MODO_POR_DEFECTO));
