/* =====================================================================
   BARRA DE PROGRESO AL SINCRONIZAR (lecturas con conector)
   Mientras «Sincronizar ahora» o «Leer Canvas ahora» leen con el conector,
   abajo de la pantalla sale una barra azul (información) con la fase:
   «Leyendo la Agenda…», «Leyendo tus prácticas…», «Leyendo Canvas…»,
   «Revisando carpetas…».

   Cuánto avanza (calcularAvanceSincronizacion), según lo que tarda cada
   fase en ESTE dispositivo (revisión de la versión 14):
   - Cada fase tiene su porción de la barra, proporcional a lo que suele
     tardar: la mediana de sus 5 últimas lecturas buenas (o un valor por
     defecto si aún no hay medidas). Se guarda en el localStorage de este
     navegador, no en la base compartida: cada dispositivo tarda lo suyo.
   - Dentro de su porción, la fase sube rápido al principio y cada vez más
     despacio, sin llegar nunca al final de su porción hasta que termina:
     a lo que suele tardar va por el 82 %, al doble por el 93 %. Así una
     fase lenta no deja la barra «casi llena» sin serlo.
   - Al terminar la última fase el salto final es pequeño (el resto de su
     porción). La barra nunca retrocede.
   - Solo llega al 100 % cuando todo ha terminado. Si todo fue bien,
     desaparece; si alguna fase falló, se queda llena y en naranja, con
     icono, «Falló: Canvas» y «Cerrar» (el motivo entero va en el aviso).
   - Si la lectura se corta de verdad (un error no previsto), se queda
     parada donde iba, también en naranja.
   Mientras dura, los botones de leer (también los manuales) se desactivan
   y una segunda pulsación no hace nada (lecturaEnCurso).

   La misma barra sale mientras se espera la confirmación de la copia de
   seguridad en claude.ai (M-05): «Esperando a que aceptes la descarga…», sin
   avance (no sabemos cuánto tardarás en contestar) y como mucho 3 minutos.
   Ver «Barra mientras se espera una descarga», al final.

   El reloj va en relojBarra para que las pruebas puedan cambiarlo por uno
   simulado (sin esperar segundos de verdad).
   Este fichero debe ir después de 30-pagina-estudios-fuentes.js.
   ===================================================================== */

// Lo que suele tardar cada fase mientras este dispositivo no la ha medido (ms)
const DURACION_POR_DEFECTO_FASES = { agenda: 8000, practicas: 10000, canvas: 6000, carpetas: 12000, calendario: 8000 };
const MEDIDAS_GUARDADAS_POR_FASE = 5;          // De cada fase se recuerdan sus 5 últimas lecturas buenas
const MS_MINIMO_MEDIDA = 500;                  // Las medidas se recortan a este intervalo para que una rara no lo estropee
const MS_MAXIMO_MEDIDA = 120000;
const TOPE_DENTRO_DE_FASE = 0.95;              // Una fase sin terminar nunca pasa del 95 % de su porción
const RAPIDEZ_DENTRO_DE_FASE = 2;              // Con 2, a lo que suele tardar va por el 82 % de su porción
const CLAVE_DURACIONES_FASES = 'panel-dispositivo:duraciones-fases';   // En el localStorage de este navegador
const MS_ENTRE_PASOS_BARRA = 250;              // Cada cuánto se repinta el avance
const MS_BARRA_LLENA_ANTES_DE_IRSE = 600;      // Cuánto se ve el 100 % antes de desaparecer (si todo fue bien)
const AVANCE_COMPLETO = 100;
const SEPARACION_BARRA_Y_AVISO = 8;            // px entre la barra y el aviso de abajo, cuando salen los dos
// Las fases posibles, en orden: su texto mientras se lee y su nombre corto si falla
const FASES_SINCRONIZACION = {
  agenda: { leyendo: 'Leyendo la Agenda…', nombre: 'la Agenda' },
  practicas: { leyendo: 'Leyendo tus prácticas…', nombre: 'prácticas' },
  canvas: { leyendo: 'Leyendo Canvas…', nombre: 'Canvas' },
  carpetas: { leyendo: 'Revisando carpetas…', nombre: 'carpetas' },
  calendario: { leyendo: 'Enviando al calendario…', nombre: 'calendario' }   // Siempre la última
};

// Reloj de la barra: lo que mide el tiempo y lo que programa los repintados (las pruebas lo cambian)
let relojBarra = {
  ahora: () => Date.now(),
  cadaIntervalo: (funcion, ms) => setInterval(funcion, ms),
  pararIntervalo: (id) => clearInterval(id),
  despues: (funcion, ms) => setTimeout(funcion, ms)
};

// Cómo va la lectura en curso (null si no hay ninguna)
// { fases: [ids], reparto, indice (fase actual), inicioFase, faseTerminada, actual, fallidas: [ids], mostrado
//   (el avance ya enseñado: nunca se baja de él), intervalo, cortada }
let lecturaEnCurso = null;
let duracionesEnMemoria = null;   // Si este navegador no deja usar localStorage, las medidas valen hasta cerrar la página

/* ----- Medidas de cada fase (en este dispositivo) ----- */

// Devuelve las medidas guardadas { fase: [ms, …] } ({} si no hay o no se pueden leer).
function leerDuracionesDeFases() {
  if (duracionesEnMemoria) return duracionesEnMemoria;
  try {
    const guardadas = JSON.parse(window.localStorage.getItem(CLAVE_DURACIONES_FASES) || '{}');
    duracionesEnMemoria = esObjetoNormal(guardadas) ? guardadas : {};
  } catch (error) {
    duracionesEnMemoria = {};   // Sin localStorage (navegación privada, algunos Artifacts) o con un valor roto
  }
  return duracionesEnMemoria;
}

// Recibe una fase y lo que ha tardado (ms); la apunta entre sus 5 últimas medidas (recortada a 0,5 s – 2 min).
function apuntarDuracionDeFase(fase, ms) {
  const duraciones = leerDuracionesDeFases();
  const medida = Math.round(Math.min(MS_MAXIMO_MEDIDA, Math.max(MS_MINIMO_MEDIDA, ms)));
  const anteriores = Array.isArray(duraciones[fase]) ? duraciones[fase] : [];
  duraciones[fase] = [...anteriores, medida].slice(-MEDIDAS_GUARDADAS_POR_FASE);
  try {
    window.localStorage.setItem(CLAVE_DURACIONES_FASES, JSON.stringify(duraciones));
  } catch (error) {
    console.warn('No se puede guardar en este navegador cuánto tarda cada fase.', error);
  }
}

// Recibe una lista de números y devuelve su mediana (el del medio; con dos en medio, su media), o null si está vacía.
function calcularMediana(valores) {
  const ordenados = valores.filter((valor) => Number.isFinite(valor)).sort((a, b) => a - b);
  if (ordenados.length === 0) return null;
  const mitad = Math.floor(ordenados.length / 2);
  return ordenados.length % 2 ? ordenados[mitad] : (ordenados[mitad - 1] + ordenados[mitad]) / 2;
}

// Recibe una fase y las medidas; devuelve lo que suele tardar (ms): la mediana de sus medidas o el valor por defecto.
function duracionEsperadaDeFase(fase, duraciones) {
  return calcularMediana(Array.isArray(duraciones[fase]) ? duraciones[fase] : []) ?? DURACION_POR_DEFECTO_FASES[fase];
}

/* ----- Cálculo (sin pantalla) ----- */

// Recibe las fases (en orden) y las medidas; devuelve la porción de cada una: [{ fase, inicio, tamano, esperado }],
// en % de la barra, proporcional a lo que suele tardar. Las porciones suman 100.
function repartirBarraEntreFases(fases, duraciones) {
  const esperados = fases.map((fase) => duracionEsperadaDeFase(fase, duraciones));
  const suma = esperados.reduce((total, ms) => total + ms, 0);
  let inicio = 0;
  return fases.map((fase, indice) => {
    const tamano = suma > 0 ? (esperados[indice] / suma) * AVANCE_COMPLETO : AVANCE_COMPLETO / fases.length;
    const porcion = { fase, inicio, tamano, esperado: esperados[indice] };
    inicio += tamano;
    return porcion;
  });
}

// Recibe { reparto, indice (fase en curso), msEnFase (lo que lleva), terminada (si ya terminó) } y devuelve el avance
// (0–100, entero): el inicio de su porción más lo que lleva dentro de ella. Sin terminar, 0,95 × (1 − e^(−2t/esperado))
// de su porción: sube rápido al principio, cada vez más despacio, y nunca llega al final de la porción.
function calcularAvanceSincronizacion({ reparto, indice, msEnFase, terminada = false }) {
  const porcion = reparto[indice];
  if (!porcion) return 0;
  const dentro = terminada ? 1
    : TOPE_DENTRO_DE_FASE * (1 - Math.exp((-RAPIDEZ_DENTRO_DE_FASE * Math.max(0, msEnFase)) / porcion.esperado));
  return Math.min(AVANCE_COMPLETO, Math.floor(porcion.inicio + porcion.tamano * dentro));
}

// Si la última lectura terminada falló en alguna fase o se cortó (para que su aviso espere a la ×)
let ultimaLecturaConFallo = false;

// Dice si la última lectura que terminó falló en alguna fase o se cortó.
function ultimaSincronizacionFallo() {
  return ultimaLecturaConFallo;
}

// Devuelve true si hay una lectura con conector en marcha (los botones de leer se desactivan).
function hayLecturaEnCurso() {
  return lecturaEnCurso !== null;
}

/* ----- Empezar, avanzar y terminar ----- */

// Recibe los ids de las fases que se van a leer, en orden. Enseña la barra y desactiva los botones de leer.
// Devuelve false (y no hace nada) si ya hay una lectura en marcha: así una doble pulsación no lee dos veces.
function empezarBarraSincronizacion(fases) {
  if (hayLecturaEnCurso()) return false;
  lecturaEnCurso = {
    fases, reparto: repartirBarraEntreFases(fases, leerDuracionesDeFases()), indice: 0, inicioFase: relojBarra.ahora(),
    faseTerminada: false, actual: fases[0], fallidas: [], mostrado: 0, intervalo: null, cortada: false
  };
  lecturaEnCurso.intervalo = relojBarra.cadaIntervalo(actualizarBarraSincronizacion, MS_ENTRE_PASOS_BARRA);
  ponerBotonesDeLectura(true);
  pintarBarraSincronizacion({ estado: 'leyendo' });
  actualizarBarraSincronizacion();
  return true;
}

// Recibe el id de la fase que empieza a leerse; la barra pasa a su porción (las anteriores cuentan como hechas, aunque
// no avisaran) y cambia el texto (si esa fase está en la lectura en curso).
function empezarFaseSincronizacion(fase) {
  if (!lecturaEnCurso || lecturaEnCurso.cortada || !lecturaEnCurso.fases.includes(fase)) return;
  Object.assign(lecturaEnCurso, { indice: lecturaEnCurso.fases.indexOf(fase), inicioFase: relojBarra.ahora(), faseTerminada: false, actual: fase });
  actualizarBarraSincronizacion();
}

// Recibe el id de la fase que ha terminado, si fue bien y { medir } (por defecto, si fue bien); la barra llega al final
// de su porción y, si falló, lo apunta. Si fue bien, apunta lo que ha tardado aunque otra fase falle después. El
// calendario «ocupado por otro dispositivo» cuenta como bien pero no se mide (no ha hecho el trabajo de verdad).
function terminarFaseSincronizacion(fase, bien, { medir = bien } = {}) {
  if (!lecturaEnCurso || lecturaEnCurso.cortada || !lecturaEnCurso.fases.includes(fase)) return;
  if (lecturaEnCurso.actual === fase && !lecturaEnCurso.faseTerminada) {
    if (medir) apuntarDuracionDeFase(fase, relojBarra.ahora() - lecturaEnCurso.inicioFase);
    lecturaEnCurso.faseTerminada = true;
  }
  if (!bien) lecturaEnCurso.fallidas.push(fase);
  actualizarBarraSincronizacion();
}

// Repinta el avance según la fase en curso y lo que lleva (lo llama el reloj cada poco). Nunca baja de lo ya enseñado.
function actualizarBarraSincronizacion() {
  if (!lecturaEnCurso || lecturaEnCurso.cortada) return;
  const calculado = calcularAvanceSincronizacion({
    reparto: lecturaEnCurso.reparto, indice: lecturaEnCurso.indice,
    msEnFase: relojBarra.ahora() - lecturaEnCurso.inicioFase, terminada: lecturaEnCurso.faseTerminada
  });
  lecturaEnCurso.mostrado = Math.max(lecturaEnCurso.mostrado, calculado);
  pintarBarraSincronizacion({ estado: 'leyendo', avance: lecturaEnCurso.mostrado, texto: FASES_SINCRONIZACION[lecturaEnCurso.actual].leyendo });
}

// La lectura se ha cortado (un error no previsto): la barra se queda parada donde iba, en naranja.
function cortarBarraSincronizacion() {
  if (!lecturaEnCurso || lecturaEnCurso.cortada) return;
  lecturaEnCurso.cortada = true;
  relojBarra.pararIntervalo(lecturaEnCurso.intervalo);
  pintarBarraSincronizacion({ estado: 'fallo', texto: `Falló: ${FASES_SINCRONIZACION[lecturaEnCurso.actual].nombre}` });
}

// Termina la lectura: si fue todo bien, la barra llega al 100 % y se va; si alguna fase falló, se queda llena y en
// naranja hasta «Cerrar» o la siguiente lectura. Si se había cortado, se queda como estaba. Vuelve a activar los botones.
function terminarBarraSincronizacion() {
  if (!lecturaEnCurso) return;
  const { cortada, fallidas, intervalo } = lecturaEnCurso;
  ultimaLecturaConFallo = cortada || fallidas.length > 0;
  relojBarra.pararIntervalo(intervalo);
  lecturaEnCurso = null;
  ponerBotonesDeLectura(false);
  if (cortada) return;
  if (fallidas.length > 0) {
    pintarBarraSincronizacion({ estado: 'fallo', avance: AVANCE_COMPLETO,
      texto: `Falló: ${fallidas.map((fase) => FASES_SINCRONIZACION[fase].nombre).join(', ')}` });
    return;
  }
  pintarBarraSincronizacion({ estado: 'leyendo', avance: AVANCE_COMPLETO, texto: 'Hecho' });
  relojBarra.despues(() => { if (!hayLecturaEnCurso()) ocultarBarraSincronizacion(); }, MS_BARRA_LLENA_ANTES_DE_IRSE);
}

// Recibe las fases y una función que lee; la ejecuta con la barra (empezar, cortar si lanza un error, terminar).
// Devuelve lo que devuelva la función, o null si ya había una lectura en marcha.
async function conBarraSincronizacion(fases, leer) {
  if (!empezarBarraSincronizacion(fases)) return null;
  try {
    return await leer();
  } catch (error) {
    cortarBarraSincronizacion();
    throw error;
  } finally {
    terminarBarraSincronizacion();
  }
}

/* ----- Interfaz ----- */

// Recibe { estado: 'leyendo' | 'fallo' | 'esperando', avance?, texto? }; pinta la barra (azul leyendo, naranja con
// icono si falló). «esperando» va vacía y sin valor: una barra de progreso sin aria-valuenow es, para un lector de
// pantalla, «no se sabe cuánto falta», que es lo que pasa mientras se espera a que contestes.
function pintarBarraSincronizacion({ estado, avance, texto }) {
  const caja = buscar('#barra-sincronizacion');
  const progreso = buscar('#barra-sincronizacion-progreso');
  const relleno = buscar('#barra-sincronizacion-relleno');
  const fallo = estado === 'fallo';
  caja.hidden = false;
  caja.classList.toggle('barra-sincronizacion-fallo', fallo);
  buscar('#barra-sincronizacion-icono').hidden = !fallo;
  buscar('#barra-sincronizacion-cerrar').hidden = !fallo;
  if (texto !== undefined) buscar('#barra-sincronizacion-texto').textContent = texto;
  if (estado === 'esperando') {
    progreso.removeAttribute('aria-valuenow');
    relleno.style.width = '0%';
  } else if (avance !== undefined || !progreso.hasAttribute('aria-valuenow')) {
    // Tras una espera, la barra vuelve a tener valor (0 si nadie dice otro)
    progreso.setAttribute('aria-valuenow', String(avance ?? 0));
    relleno.style.width = `${avance ?? 0}%`;
  }
  const textoActual = buscar('#barra-sincronizacion-texto').textContent;
  const valor = progreso.getAttribute('aria-valuenow');
  progreso.setAttribute('aria-valuetext', valor === null ? textoActual : `${textoActual} ${valor} %`);
  medirBarraSincronizacion();
}

// Esconde la barra (al terminar bien o con «Cerrar»).
function ocultarBarraSincronizacion() {
  buscar('#barra-sincronizacion').hidden = true;
  medirBarraSincronizacion();
}

// Deja en --alto-barra-sincronizacion lo que mide la barra más su separación (0 si no se ve): el aviso de abajo se
// coloca encima de ella.
function medirBarraSincronizacion() {
  const caja = buscar('#barra-sincronizacion');
  document.documentElement.style.setProperty('--alto-barra-sincronizacion', `${caja.hidden ? 0 : caja.offsetHeight + SEPARACION_BARRA_Y_AVISO}px`);
}

// Recibe si hay una lectura en marcha; desactiva (o vuelve a activar) los botones de leer, también los de la página,
// en el momento, y repinta la página.
function ponerBotonesDeLectura(desactivados) {
  buscar('#boton-sincronizar').disabled = desactivados;
  buscar('#barra-sincronizacion-cerrar').disabled = desactivados;
  aplicarEstadoBotonesDeLectura(document, desactivados);
  programarRepintado();
}

// Recibe dónde buscar y si van desactivados (por defecto, si hay una lectura en marcha); pone así los botones de leer
// de la página (los que llevan data-boton-lectura). pintarPagina lo llama justo después de poner el HTML: la vista se
// construye antes de su último await, y si una lectura empezaba o terminaba en ese hueco, el botón salía al revés
// hasta el siguiente repintado (REGISTRO_INCIDENCIAS.md · I-19, 10 nov).
function aplicarEstadoBotonesDeLectura(raiz, desactivados = hayLecturaEnCurso()) {
  raiz.querySelectorAll('[data-boton-lectura]').forEach((boton) => { boton.disabled = desactivados; });
}

// Devuelve los atributos de un botón de leer de la página: la marca data-boton-lectura y desactivado mientras hay una
// lectura en marcha.
function atributoBotonDeLectura() {
  return ` data-boton-lectura${hayLecturaEnCurso() ? ' disabled' : ''}`;
}

buscar('#barra-sincronizacion-icono').innerHTML = ICONO_AVISO;
// «Cerrar»: esconde la barra y lleva el foco a «Sincronizar ahora» (el botón pulsado deja de verse)
buscar('#barra-sincronizacion-cerrar').addEventListener('click', () => {
  ocultarBarraSincronizacion();
  buscar('#boton-sincronizar').focus();
});

/* ----- Barra mientras se espera una descarga (copia de seguridad en claude.ai, M-05) -----
   En claude.ai la copia no se guarda hasta que aceptas la confirmación de Claude, y no sabemos cuánto tardarás: la
   barra dice que espera y no avanza. Si una lectura está usando la barra, la barra sigue siendo suya.
   Si a los 3 minutos no ha llegado respuesta, se deja de esperar (la barra desaparece y quien llama avisa); si la
   respuesta llega después, se le pasa a alLlegarTarde. Una confirmación caducada llega como «declined», un no. */
const ESPERA_MAXIMA_DESCARGA_MS = 3 * 60 * 1000;
const TEXTO_ESPERANDO_DESCARGA = 'Esperando a que aceptes la descarga…';
const SIN_RESPUESTA_DE_DESCARGA = 'sin-respuesta';

// Recibe la respuesta pendiente de una confirmación de descarga (promesa de true o false, que nunca falla) y
// { alLlegarTarde(guardado) }. Devuelve una promesa con true o false, o SIN_RESPUESTA_DE_DESCARGA si a los 3 minutos
// no ha llegado nada.
function esperarRespuestaDeDescarga(respuesta, { alLlegarTarde }) {
  const usaBarra = !hayLecturaEnCurso();
  if (usaBarra) pintarBarraSincronizacion({ estado: 'esperando', texto: TEXTO_ESPERANDO_DESCARGA });
  return new Promise((resolver) => {
    let terminada = false;
    // Recibe el resultado; termina la espera (devuelve true) o, si ya había terminado, no hace nada (devuelve false)
    const terminar = (resultado) => {
      if (terminada) return false;
      terminada = true;
      if (usaBarra && !hayLecturaEnCurso()) ocultarBarraSincronizacion();
      resolver(resultado);
      return true;
    };
    respuesta.then((guardado) => {
      if (!terminar(guardado)) alLlegarTarde(guardado);
    });
    relojBarra.despues(() => terminar(SIN_RESPUESTA_DE_DESCARGA), ESPERA_MAXIMA_DESCARGA_MS);
  });
}
