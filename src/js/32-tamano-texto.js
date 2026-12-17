/* =====================================================================
   TAMAÑO DEL TEXTO (M-04)
   Es un ajuste de CADA dispositivo: el móvil y el ordenador no tienen por
   qué coincidir. Por eso no va en el Store (que en claude.ai es la base
   compartida entre dispositivos) ni en la copia de seguridad: se guarda en
   el localStorage de este navegador. Con la anchura del panel (33-ancho-cajon.js),
   las tarjetas plegadas (37) y lo que tarda cada fase de la barra de progreso
   (38), son las excepciones a «solo el Store habla con localStorage». Su clave
   no empieza por PREFIJO_CLAVES ('panel:'),
   así que el Store y la copia de seguridad no la ven nunca.

   Cómo se aplica: una sola variable CSS, --escala, multiplica el tamaño de
   letra de html, y todos los textos están en rem (ver 01-base.css). Solo
   cambia el texto. Los altos de la cabecera y de la barra inferior del
   móvil cambian con él y se vuelven a medir solos (12-cabecera.js).
   ===================================================================== */

const TAMANOS_TEXTO = [85, 100, 115, 130, 150];  // En %, de menor a mayor
const TAMANO_TEXTO_NORMAL = 100;
const CLAVE_TAMANO_TEXTO = 'panel-dispositivo:tamanoTexto';
const POR_CIENTO = 100;

let tamanoTextoActual = TAMANO_TEXTO_NORMAL;

/* ----- Datos: guardar y leer en este navegador ----- */

// Devuelve el tamaño guardado en este navegador, o el normal si no hay ninguno válido o no se puede leer.
function leerTamanoTexto() {
  try {
    const guardado = Number(window.localStorage.getItem(CLAVE_TAMANO_TEXTO));
    return TAMANOS_TEXTO.includes(guardado) ? guardado : TAMANO_TEXTO_NORMAL;
  } catch (error) {
    return TAMANO_TEXTO_NORMAL;  // Sin localStorage (navegación privada, algunos Artifacts)
  }
}

// Recibe un tamaño y lo guarda en este navegador. Si no se puede, vale hasta cerrar la página.
function guardarTamanoTexto(tamano) {
  try {
    window.localStorage.setItem(CLAVE_TAMANO_TEXTO, String(tamano));
  } catch (error) {
    console.warn('No se puede guardar el tamaño del texto en este navegador.', error);
  }
}

/* ----- Interfaz ----- */

// Recibe el botón (A− o A+), su nombre y si ya no se puede ir más allá; le pone nombre accesible y estado.
// Se usa aria-disabled (no disabled) para que el foco no se pierda al llegar al límite.
function actualizarBotonTamano(boton, nombre, enElLimite) {
  const texto = `${nombre}, ahora al ${tamanoTextoActual} %`;
  boton.setAttribute('aria-label', texto);
  boton.title = texto;
  boton.setAttribute('aria-disabled', String(enElLimite));
}

// Recibe un tamaño (%) y lo aplica a toda la página; pone al día A−, A+ y, si está a la vista, Ajustes.
function aplicarTamanoTexto(tamano) {
  tamanoTextoActual = tamano;
  document.documentElement.style.setProperty('--escala', String(tamano / POR_CIENTO));
  const posicion = TAMANOS_TEXTO.indexOf(tamano);
  actualizarBotonTamano(buscar('#texto-menor'), 'Texto más pequeño (A−)', posicion === 0);
  actualizarBotonTamano(buscar('#texto-mayor'), 'Texto más grande (A+)', posicion === TAMANOS_TEXTO.length - 1);
  const opcion = buscar(`input[name="tamano-texto"][value="${tamano}"]`);
  if (opcion) opcion.checked = true;
}

// Recibe un tamaño: lo aplica, lo guarda en este navegador y lo anuncia.
function elegirTamanoTexto(tamano) {
  aplicarTamanoTexto(tamano);
  guardarTamanoTexto(tamano);
  mostrarNotificacion(`Texto al ${tamano} %.`);
}

// Recibe +1 (A+) o −1 (A−) y pasa al tamaño siguiente o anterior, si lo hay.
function cambiarTamanoTexto(paso) {
  const posicion = TAMANOS_TEXTO.indexOf(tamanoTextoActual) + paso;
  if (posicion < 0 || posicion >= TAMANOS_TEXTO.length) return;
  elegirTamanoTexto(TAMANOS_TEXTO[posicion]);
}

// Devuelve la tarjeta de Ajustes · Este dispositivo: un botón por tamaño (radios con aspecto de botón).
function htmlTamanoTexto() {
  const opciones = TAMANOS_TEXTO.map((tamano) => `
    <label><input type="radio" name="tamano-texto" value="${tamano}" data-clave-foco="tamano-texto-${tamano}"
      ${tamano === tamanoTextoActual ? 'checked' : ''}><span>${tamano} %${tamano === TAMANO_TEXTO_NORMAL ? ' (normal)' : ''}</span></label>`).join('');
  return `
    <section class="tarjeta" aria-labelledby="titulo-tamano-texto">
      <h2 id="titulo-tamano-texto" tabindex="-1">Tamaño del texto</h2>
      <fieldset class="grupo-opciones" aria-describedby="ayuda-tamano-texto">
        <legend class="solo-lector">Tamaño del texto</legend>
        <div class="opciones-chip">${opciones}</div>
      </fieldset>
      <p class="ayuda" id="ayuda-tamano-texto">Más pequeño para ver más cosas a la vez; más grande si cuesta leer. Se aplica al momento y solo en este dispositivo: el móvil y el ordenador pueden tener tamaños distintos. También con los botones A− y A+ de la cabecera.</p>
    </section>`;
}

registrarAcciones({
  'texto-menor': () => cambiarTamanoTexto(-1),
  'texto-mayor': () => cambiarTamanoTexto(1)
});
registrarCambio('input[name="tamano-texto"]', (opcion) => elegirTamanoTexto(Number(opcion.value)));

// Se aplica en cuanto se carga el código, antes de pintar las páginas, para que no se vea un salto de tamaño
aplicarTamanoTexto(leerTamanoTexto());
