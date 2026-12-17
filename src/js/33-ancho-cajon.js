/* =====================================================================
   ANCHURA DEL PANEL LATERAL (PC)
   Un asa en el borde izquierdo del panel «Calendario y tareas» cambia su
   anchura: se arrastra con el ratón o se mueve con el teclado (es un
   separador: flechas, Inicio y Fin). Como el tamaño del texto, es un ajuste
   de CADA dispositivo: se guarda en el localStorage de este navegador, no en
   el Store (la base compartida) ni en la copia de seguridad. Su clave no
   empieza por PREFIJO_CLAVES ('panel:'), así que el Store no la ve.
   En móvil no hay asa: el cajón es una hoja inferior a todo lo ancho.

   Cómo se aplica: la variable CSS --ancho-cajon (01-base.css). La columna
   principal se estrecha lo que crece el panel y sus tarjetas se recolocan.
   ===================================================================== */

const ANCHO_CAJON_MINIMO = 320;   // px
const ANCHO_CAJON_MAXIMO = 560;   // px
const ANCHO_CAJON_NORMAL = 360;   // px (el de 01-base.css)
const PASO_ANCHO_CAJON = 16;      // px que se mueve con cada flecha
const CLAVE_ANCHO_CAJON = 'panel-dispositivo:anchoCajon';

let anchoCajonActual = ANCHO_CAJON_NORMAL;

/* ----- Datos: guardar y leer en este navegador ----- */

// Recibe un número y lo deja dentro de los límites del panel (redondeado a px enteros).
function limitarAnchoCajon(ancho) {
  return Math.min(ANCHO_CAJON_MAXIMO, Math.max(ANCHO_CAJON_MINIMO, Math.round(ancho)));
}

// Devuelve la anchura guardada en este navegador, o la normal si no hay ninguna válida o no se puede leer.
function leerAnchoCajon() {
  try {
    const guardado = window.localStorage.getItem(CLAVE_ANCHO_CAJON);
    const ancho = Number(guardado);
    // Un valor fuera de los límites (o que no es un número) no se recorta: se ignora
    return guardado !== null && Number.isInteger(ancho) && ancho === limitarAnchoCajon(ancho) ? ancho : ANCHO_CAJON_NORMAL;
  } catch (error) {
    return ANCHO_CAJON_NORMAL;  // Sin localStorage (navegación privada, algunos Artifacts)
  }
}

// Recibe una anchura y la guarda en este navegador. Si no se puede, vale hasta cerrar la página.
function guardarAnchoCajon(ancho) {
  try {
    window.localStorage.setItem(CLAVE_ANCHO_CAJON, String(ancho));
  } catch (error) {
    console.warn('No se puede guardar la anchura del panel en este navegador.', error);
  }
}

/* ----- Interfaz ----- */

// Recibe una anchura (px); la aplica al panel y pone al día el valor que anuncia el asa.
function aplicarAnchoCajon(ancho) {
  anchoCajonActual = limitarAnchoCajon(ancho);
  document.documentElement.style.setProperty('--ancho-cajon', `${anchoCajonActual}px`);
  const asa = buscar('#asa-cajon');
  asa.setAttribute('aria-valuenow', String(anchoCajonActual));
  asa.setAttribute('aria-valuetext', `${anchoCajonActual} píxeles`);
}

// Recibe una anchura: la aplica y la guarda en este navegador.
function elegirAnchoCajon(ancho) {
  aplicarAnchoCajon(ancho);
  guardarAnchoCajon(anchoCajonActual);
}

// Recibe la tecla pulsada en el asa y devuelve la anchura nueva, o null si esa tecla no la cambia.
// El panel está a la derecha: la flecha izquierda lo ensancha (el asa va hacia la izquierda) y la derecha lo estrecha.
function anchoSegunTecla(tecla) {
  const nuevas = {
    ArrowLeft: anchoCajonActual + PASO_ANCHO_CAJON,
    ArrowRight: anchoCajonActual - PASO_ANCHO_CAJON,
    Home: ANCHO_CAJON_MINIMO,
    End: ANCHO_CAJON_MAXIMO
  };
  return tecla in nuevas ? nuevas[tecla] : null;
}

// Prepara el asa: arrastrar con el ratón (o el dedo en una pantalla táctil de PC) y mover con el teclado.
// setPointerCapture hace que el asa siga recibiendo el movimiento aunque el cursor salga de ella al arrastrar.
function prepararAsaCajon() {
  const asa = buscar('#asa-cajon');
  asa.setAttribute('aria-valuemin', String(ANCHO_CAJON_MINIMO));
  asa.setAttribute('aria-valuemax', String(ANCHO_CAJON_MAXIMO));
  asa.addEventListener('pointerdown', (evento) => {
    if (evento.button !== 0) return;
    evento.preventDefault();  // Que arrastrar no seleccione texto
    asa.setPointerCapture(evento.pointerId);
    asa.classList.add('arrastrando');
  });
  asa.addEventListener('pointermove', (evento) => {
    if (!asa.hasPointerCapture(evento.pointerId)) return;
    // La anchura es lo que va del cursor al borde derecho del panel
    aplicarAnchoCajon(buscar('#cajon').getBoundingClientRect().right - evento.clientX);
  });
  const soltar = (evento) => {
    if (!asa.classList.contains('arrastrando')) return;
    asa.classList.remove('arrastrando');
    if (asa.hasPointerCapture(evento.pointerId)) asa.releasePointerCapture(evento.pointerId);
    guardarAnchoCajon(anchoCajonActual);
  };
  asa.addEventListener('pointerup', soltar);
  asa.addEventListener('pointercancel', soltar);
  asa.addEventListener('keydown', (evento) => {
    const nuevo = anchoSegunTecla(evento.key);
    if (nuevo === null) return;
    evento.preventDefault();  // Que las flechas no desplacen la página
    elegirAnchoCajon(nuevo);
  });
}

// Se aplica en cuanto se carga el código, antes de pintar las páginas, para que el panel no cambie de golpe
prepararAsaCajon();
aplicarAnchoCajon(leerAnchoCajon());
