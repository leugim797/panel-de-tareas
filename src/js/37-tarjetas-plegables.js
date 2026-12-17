/* =====================================================================
   TARJETAS PLEGABLES
   Las tarjetas con mucha información llevan una flecha en la esquina
   superior derecha para plegarlas y desplegarlas. Plegada se ve solo la
   cabecera: el título, su contador y, si dentro hay algo que requiere
   atención, un aviso corto (icono + frase, en naranja: la flecha nunca).
   Si lo de dentro es solo información, va en azul y con otro icono (la
   «i» en un círculo); si hay las dos cosas, primero el aviso.

   Cómo se usa: la tarjeta lleva en su HTML data-plegable="<clave>" y, si
   hace falta, data-aviso-plegada="<frase corta>" (naranja) y
   data-info-plegada="<frase corta>" (azul). Después de pintar la
   página, prepararTarjetasPlegables mete todo lo que va tras la cabecera
   en un cuerpo (el que se oculta) y añade el botón. Así un mismo
   mecanismo sirve para todas, sin tocar cómo se pinta cada una.

   Como el tamaño del texto, se recuerda en CADA dispositivo: en el
   localStorage de este navegador, no en el Store (la base compartida) ni en
   la copia de seguridad. Si se va a algo de dentro de una tarjeta plegada
   (el foco tras una acción, «Ir a…»), la tarjeta se abre sola por ahora,
   sin cambiar lo guardado: al recargar vuelve a salir plegada.

   Desplegables dentro de otros (M-07, v30): al plegar una tarjeta o al
   cerrarse un <details>, los <details> de dentro se cierran, y al volver a
   abrirlo salen cerrados. Las secciones que recuerdan en memoria cuáles
   están abiertos los olvidan (enganche alCerrarDesplegables); al abrir una
   tarjeta con su flecha, la sección puede volver a abrir lo que toque
   (enganche alAbrirTarjeta; por ejemplo, un buscador con texto escrito).
   ===================================================================== */

const CLAVE_TARJETAS_PLEGADAS = 'panel-dispositivo:plegados';
// Las que empiezan plegadas mientras no se toquen en este dispositivo; las demás empiezan abiertas
const TARJETAS_PLEGADAS_POR_DEFECTO = ['pendientes-apuntar', 'cambios-fuentes', 'por-revisar-carpetas', 'novedades-carpetas', 'descartadas', 'hechas-estudios'];
const ICONO_PLEGAR = '<svg class="icono icono-plegar" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>';

let preferenciasPlegado = null;              // { clave: true (plegada) | false (abierta) }; se lee una vez
const tarjetasAbiertasPorAhora = new Set();  // Abiertas solas (por el foco o un «Ir a…»): no se guardan

/* ----- Datos: guardar y leer en este navegador ----- */

// Devuelve lo que se ha plegado o abierto a mano en este navegador ({} si nada o si no se puede leer).
function leerPreferenciasPlegado() {
  if (preferenciasPlegado) return preferenciasPlegado;
  try {
    const guardadas = JSON.parse(window.localStorage.getItem(CLAVE_TARJETAS_PLEGADAS) || '{}');
    preferenciasPlegado = esObjetoNormal(guardadas) ? guardadas : {};
  } catch (error) {
    preferenciasPlegado = {};  // Sin localStorage (navegación privada, algunos Artifacts) o con un valor roto
  }
  return preferenciasPlegado;
}

// Recibe la clave de una tarjeta y si queda plegada; lo guarda. Si no se puede, vale hasta cerrar la página.
function guardarPreferenciaPlegado(clave, plegada) {
  const preferencias = leerPreferenciasPlegado();
  preferencias[clave] = plegada;
  try {
    window.localStorage.setItem(CLAVE_TARJETAS_PLEGADAS, JSON.stringify(preferencias));
  } catch (error) {
    console.warn('No se puede guardar en este navegador qué tarjetas están plegadas.', error);
  }
}

// Recibe la clave de una tarjeta y devuelve si se pinta plegada.
function estaPlegada(clave) {
  if (tarjetasAbiertasPorAhora.has(clave)) return false;
  const guardada = leerPreferenciasPlegado()[clave];
  return typeof guardada === 'boolean' ? guardada : TARJETAS_PLEGADAS_POR_DEFECTO.includes(clave);
}

// Preferencias sueltas de este dispositivo (p. ej. el orden de «Hechas» en Estudios): texto bajo 'panel-dispositivo:<nombre>'.
// Las secciones no tocan localStorage: usan estas dos. Devuelve null si no hay nada guardado o no se puede leer.
function leerPreferenciaDeDispositivo(nombre) {
  try {
    return window.localStorage.getItem(`panel-dispositivo:${nombre}`);
  } catch (error) {
    return null;  // Sin localStorage (navegación privada, algunos Artifacts)
  }
}

// Recibe el nombre de la preferencia y su valor (texto); lo guarda en este navegador. Si no se puede, vale hasta cerrar la página.
function guardarPreferenciaDeDispositivo(nombre, valor) {
  try {
    window.localStorage.setItem(`panel-dispositivo:${nombre}`, valor);
  } catch (error) {
    console.warn('No se puede guardar esta preferencia en este navegador.', error);
  }
}

/* ----- Interfaz ----- */

// Recibe el contenedor recién pintado y prepara todas sus tarjetas plegables.
function prepararTarjetasPlegables(contenedor) {
  buscarTodos('section.tarjeta[data-plegable]', contenedor).forEach(prepararTarjetaPlegable);
}

// Recibe una tarjeta con data-plegable: junta su cabecera (título, contador, aviso e información) a la izquierda y la flecha a la
// derecha, mete el resto en su cuerpo y la deja plegada o abierta según corresponda.
function prepararTarjetaPlegable(tarjeta) {
  const clave = tarjeta.dataset.plegable;
  const cabecera = cabeceraDeTarjeta(tarjeta);
  const cuerpo = document.createElement('div');
  cuerpo.className = 'tarjeta-cuerpo';
  cuerpo.id = `cuerpo-${clave}`;
  while (cabecera.nextSibling) cuerpo.append(cabecera.nextSibling);
  tarjeta.append(cuerpo);

  const texto = document.createElement('div');
  texto.className = 'tarjeta-cabecera-texto';
  texto.append(...cabecera.childNodes);
  if (tarjeta.dataset.avisoPlegada) {
    texto.insertAdjacentHTML('beforeend', `<span class="aviso-plegada">${ICONO_AVISO}${escaparHTML(tarjeta.dataset.avisoPlegada)}</span>`);
  }
  if (tarjeta.dataset.infoPlegada) {
    texto.insertAdjacentHTML('beforeend', `<span class="info-plegada">${ICONO_INFO}${escaparHTML(tarjeta.dataset.infoPlegada)}</span>`);
  }
  const titulo = buscar('h2', texto).textContent.trim();
  cabecera.append(texto);
  cabecera.insertAdjacentHTML('beforeend', `
    <button type="button" class="boton-plegar" data-accion="plegar-tarjeta" data-clave-foco="plegar-${escaparHTML(clave)}"
      aria-controls="${escaparHTML(cuerpo.id)}" aria-label="Plegar o desplegar «${escaparHTML(titulo)}»">${ICONO_PLEGAR}</button>`);
  aplicarPlegado(tarjeta, estaPlegada(clave));
}

// Recibe una tarjeta y devuelve su cabecera. Si solo tiene un título suelto, lo mete en una cabecera nueva.
function cabeceraDeTarjeta(tarjeta) {
  const primero = tarjeta.firstElementChild;
  if (primero.classList.contains('tarjeta-cabecera')) return primero;
  const cabecera = document.createElement('div');
  cabecera.className = 'tarjeta-cabecera';
  primero.before(cabecera);
  cabecera.append(primero);
  return cabecera;
}

// Recibe una tarjeta ya preparada y si va plegada; oculta o enseña su cuerpo y pone al día la flecha, el aviso y la información.
function aplicarPlegado(tarjeta, plegada) {
  tarjeta.classList.toggle('tarjeta-plegada', plegada);
  buscar(':scope > .tarjeta-cuerpo', tarjeta).hidden = plegada;
  buscar(':scope > .tarjeta-cabecera > .boton-plegar', tarjeta).setAttribute('aria-expanded', String(!plegada));
  // El aviso y la información cortos solo hacen falta plegada: abierta, lo completo ya se ve dentro
  buscarTodos(':scope > .tarjeta-cabecera .aviso-plegada, :scope > .tarjeta-cabecera .info-plegada', tarjeta)
    .forEach((corto) => { corto.hidden = !plegada; });
}

// Recibe la flecha pulsada; pliega o despliega su tarjeta y lo recuerda en este dispositivo. Al plegarla se cierran
// los desplegables de dentro; al abrirla, se avisa a las secciones (alAbrirTarjeta).
// No repinta la página: el foco se queda en la flecha.
function alternarTarjetaPlegable(boton) {
  const tarjeta = boton.closest('section.tarjeta[data-plegable]');
  const clave = tarjeta.dataset.plegable;
  const plegada = !estaPlegada(clave);
  tarjetasAbiertasPorAhora.delete(clave);
  guardarPreferenciaPlegado(clave, plegada);
  aplicarPlegado(tarjeta, plegada);
  if (plegada) cerrarDesplegablesDentro(buscar(':scope > .tarjeta-cuerpo', tarjeta));
  else seccionesEnOrden().forEach((seccion) => seccion.enganches.alAbrirTarjeta?.(tarjeta));
}

// Recibe el elemento al que se va a llevar el foco o la pantalla. Si está en una tarjeta plegada (y no es su
// flecha), la abre solo por ahora: lo guardado no cambia.
function abrirTarjetaQueContiene(elemento) {
  const tarjeta = elemento && elemento.closest('section.tarjeta-plegada[data-plegable]');
  if (!tarjeta || elemento.closest('.boton-plegar')) return;
  tarjetasAbiertasPorAhora.add(tarjeta.dataset.plegable);
  aplicarPlegado(tarjeta, false);
}

// Recibe una tarjeta que se abrió solo por ahora (abrirTarjetaQueContiene); la deja como está guardada en este
// dispositivo, plegada o abierta. Por ejemplo, un buscador que la abrió porque tenía resultados y ya no los tiene.
function volverAlPlegadoGuardado(tarjeta) {
  tarjetasAbiertasPorAhora.delete(tarjeta.dataset.plegable);
  const estabaAbierta = !tarjeta.classList.contains('tarjeta-plegada');
  const plegada = estaPlegada(tarjeta.dataset.plegable);
  aplicarPlegado(tarjeta, plegada);
  if (plegada && estabaAbierta) cerrarDesplegablesDentro(buscar(':scope > .tarjeta-cuerpo', tarjeta));
}

/* ----- Desplegables que se recuerdan abiertos en memoria ----- */

// Recibe el <summary> pulsado (con ratón, Intro o Espacio) y dónde se apuntan los abiertos; apunta si su <details>
// queda abierto. El clic llega antes de que el navegador lo abra o lo cierre, así que quedará al revés de como está
// ahora. No repinta: lo hace el navegador. Lo usan los grupos de las carpetas (Estudios) y los pasos del tablero
// (Proyectos); estaba en 39c-carpetas-interfaz.js hasta M-06.
function apuntarSiQuedaAbierto(resumen, abiertos, clave) {
  if (resumen.parentElement.open) abiertos.delete(clave);
  else abiertos.add(clave);
}

/* ----- Desplegables dentro de otros ----- */

// Recibe lo que se acaba de cerrar (el cuerpo de una tarjeta plegada o un <details>); cierra los <details> abiertos
// de dentro y avisa a las secciones (alCerrarDesplegables) para que olviden los que recordaban abiertos ahí dentro.
// Cerrar un <details> lanza su evento toggle, que vuelve a llegar aquí para lo que tenga dentro: no pasa nada.
function cerrarDesplegablesDentro(contenedor) {
  buscarTodos('details[open]', contenedor).forEach((desplegable) => { desplegable.open = false; });
  seccionesEnOrden().forEach((seccion) => seccion.enganches.alCerrarDesplegables?.(contenedor));
}

// Recibe el evento toggle de un <details> (llega después de abrirse o cerrarse, lo haga quien lo haga: un clic, el
// teclado o el código); si se ha cerrado, cierra los de dentro.
function alCambiarDesplegable(evento) {
  if (evento.target.matches('details') && !evento.target.open) cerrarDesplegablesDentro(evento.target);
}

registrarAcciones({
  'plegar-tarjeta': alternarTarjetaPlegable
});
