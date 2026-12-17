/* =====================================================================
   INTERFAZ DE LAS CARPETAS DEL AULA (M-07)
   Lo que se pinta de las carpetas en Estudios y en Hoy: «Por revisar» (los
   archivos nuevos que esperan el check, I-19) y «Novedades en las carpetas»,
   el aviso de lo alto de Hoy, el check y «Marcar los N como revisados», los
   dos con «Deshacer». Los datos están en 39-carpetas.js (foto y novedades)
   y en 39b-carpetas-pendientes.js (por revisar).

   Dos tarjetas seguidas, al final de Estudios (M-07, 11 nov):
   - «Por revisar»: solo si hay carpeta del aula en Ajustes. Plegada, avisa
     en naranja «Hay archivos sin revisar» (pide hacer algo; el número ya
     va en el contador, v30).
   - «Novedades en las carpetas»: por categorías (Nuevos, Modificados,
     Eliminados). Plegada, dice en azul «Hay novedades sin ver».
   En las dos, los archivos van en grupos por carpeta principal (la primera
   carpeta de la ruta; los sueltos, en «(raíz)», siempre el último). Cada
   grupo es un <details> que empieza plegado; cuáles están abiertos se
   recuerda en memoria (no en el Store ni en este navegador) para que un
   repintado no los cierre.
   Cada fila (M-07, paso 4): en la primera línea, la subcarpeta dentro de la
   carpeta principal y el nombre («Unidad 3 · tema3.pdf»; el grupo ya dice
   la carpeta principal); lo demás (cuándo se detectó, la ruta,
   la fecha del archivo y lo de antes) en un «Detalles» plegado, que también
   se recuerda abierto en memoria. Al plegar la tarjeta o cerrar un grupo, lo
   de dentro se cierra y se olvida (enganche alCerrarDesplegables, v30).
   Buscador (M-07, paso 5): encima de las dos tarjetas, solo con carpeta del
   aula. Filtra en la página mientras escribes, sin repintar (el foco se
   queda en el campo), por el nombre y la ruta completa, sin distinguir
   mayúsculas ni tildes. No guarda nada: el texto se recuerda en memoria y
   se vuelve a aplicar si la página se repinta (enganche alPintar).
   Parejas (M-07, paso 6): un archivo nuevo con el mismo nombre y la misma
   fecha que otro, en otra ruta, dice «Posible movimiento de …» (el otro ya no
   está) o «Copia en …» (el otro sigue); el eliminado, «Posible movimiento
   a …». Se calcula al pintar con la foto y no cambia ningún dato.
   ===================================================================== */

/* ----- Grupos por carpeta principal ----- */

const GRUPO_POR_REVISAR = 'por-revisar';   // Primera parte de la clave de los grupos de «Por revisar»
const gruposCarpetasAbiertos = new Set();  // Claves de los grupos abiertos (claveGrupoCarpetas); solo en memoria

// Recibe dónde está el grupo («por-revisar» o el título de la categoría) y su carpeta; devuelve su clave.
function claveGrupoCarpetas(donde, carpeta) {
  return `${donde}|${carpeta}`;
}

// Recibe una lista de archivos o novedades (con el campo asignatura); devuelve [[carpeta, elementos]], en el orden en
// que aparece cada carpeta por primera vez.
function agruparPorCarpetaPrincipal(elementos) {
  const grupos = new Map();
  for (const elemento of elementos) {
    const carpeta = elemento.asignatura || CARPETA_RAIZ_DEL_AULA;
    if (!grupos.has(carpeta)) grupos.set(carpeta, []);
    grupos.get(carpeta).push(elemento);
  }
  return [...grupos.entries()];
}

// Recibe cuántos hay; devuelve el número de un título de grupo o de categoría, «(N)», en un <span> que guarda el total:
// mientras se busca, el buscador lo cambia a «(1 de N)» (ver filtrarTarjetaCarpetas).
function htmlCuantosCarpetas(cuantos) {
  return `<span class="cuantos-carpetas" data-total="${cuantos}">(${cuantos})</span>`;
}

// Recibe dos grupos [carpeta, elementos]; devuelve el orden alfabético de su carpeta, con «(raíz)» al final.
function compararCarpetasConRaizAlFinal([carpetaA], [carpetaB]) {
  return (carpetaA === CARPETA_RAIZ_DEL_AULA) - (carpetaB === CARPETA_RAIZ_DEL_AULA) || carpetaA.localeCompare(carpetaB, 'es');
}

// Recibe la clave del grupo, su carpeta, el HTML de sus filas, cuántas son y si tiene que abrirse (el foco va a una de
// sus casillas); devuelve el <details>. Su <summary> («Carpeta (N)») es nativo: funciona con teclado y el lector de
// pantalla dice si está abierto o cerrado. La flecha gira como la de las tarjetas plegables.
function htmlGrupoCarpetas(clave, carpeta, filas, cuantos, abrir = false) {
  if (abrir) gruposCarpetasAbiertos.add(clave);   // Se queda abierto también en los repintados siguientes
  const abierto = gruposCarpetasAbiertos.has(clave);
  return `
      <details class="grupo-carpetas" data-grupo-carpetas="${escaparHTML(clave)}"${abierto ? ' open' : ''}>
        <summary class="resumen-plegable" data-accion="alternar-grupo-carpetas" data-clave-foco="${escaparHTML(`grupo-${clave}`)}">${ICONO_PLEGAR}<span>${escaparHTML(carpeta)} ${htmlCuantosCarpetas(cuantos)}</span></summary>
        ${filas}
      </details>`;
}

/* ----- Filas: primera línea y «Detalles» ----- */

const detallesCarpetasAbiertos = new Set();  // Claves de los «Detalles» abiertos (data-detalle-carpetas); solo en memoria
const TEXTO_DETALLES_CARPETAS = 'Detalles';

// Recibe un archivo (con ruta y carpeta principal, «asignatura»); devuelve las carpetas que hay entre la carpeta
// principal y el archivo («Unidad 3», o «Bloque 2/Unidad 2» si hay varias), o '' si está directamente en la
// carpeta principal o en «(raíz)».
function subcarpetaDeArchivo({ ruta, asignatura }) {
  const carpetas = String(ruta || '').split('/').slice(0, -1);
  if (!asignatura || asignatura === CARPETA_RAIZ_DEL_AULA) return '';
  return (carpetas[0] === asignatura ? carpetas.slice(1) : carpetas).join('/');
}

// Recibe la ruta de una carpeta y la carpeta principal de su grupo; devuelve la ruta sin la carpeta principal
// («Asignatura/Tema viejo» → «Tema viejo»). Si no empieza por ella (una carpeta que ha cambiado de asignatura) o es
// la propia carpeta principal, la devuelve entera: si no, no se sabría de dónde viene.
function sinCarpetaPrincipal(ruta, carpetaPrincipal) {
  const prefijo = `${carpetaPrincipal}/`;
  return carpetaPrincipal && ruta.startsWith(prefijo) && ruta.length > prefijo.length ? ruta.slice(prefijo.length) : ruta;
}

// Recibe un archivo (nombre, ruta y carpeta principal); devuelve la primera línea de su fila: «subcarpeta · nombre»,
// o solo el nombre si no hay subcarpeta. La carpeta principal no se repite: la dice el grupo. El nombre puede
// partirse en cualquier sitio: uno largo no estira la fila ni la casilla (lección de I-17).
function htmlTituloFilaCarpetas(archivo) {
  const subcarpeta = subcarpetaDeArchivo(archivo);
  return `<span class="fila-carpetas-titulo">${subcarpeta ? `<span class="fila-carpetas-subcarpeta">${escaparHTML(subcarpeta)}</span> · ` : ''}`
    + `<span class="novedad-carpetas-nombre">${escaparHTML(archivo.nombre)}</span></span>`;
}

// Recibe la clave de la fila, de qué es (para el lector de pantalla: «Detalles: nombre») y sus líneas de texto (las
// vacías no salen); devuelve el <details> «Detalles», plegado salvo que se dejara abierto. Su <summary> mide 44 px.
function htmlDetalleCarpetas(clave, deQue, lineas) {
  const abierto = detallesCarpetasAbiertos.has(clave);
  return `
          <details class="detalle-carpetas" data-detalle-carpetas="${escaparHTML(clave)}"${abierto ? ' open' : ''}>
            <summary class="resumen-plegable" data-accion="alternar-detalle-carpetas" data-clave-foco="${escaparHTML(`detalle-${clave}`)}"
              aria-label="${escaparHTML(`${TEXTO_DETALLES_CARPETAS}: ${deQue}`)}">${ICONO_PLEGAR}<span>${TEXTO_DETALLES_CARPETAS}</span></summary>
            <div class="detalle-carpetas-contenido">${lineas.filter(Boolean).join('')}</div>
          </details>`;
}

// Recibe el texto de una línea del detalle y una clase opcional; devuelve su <span> (una línea cada uno).
function htmlLineaDetalleCarpetas(texto, clase = '') {
  return `<span${clase ? ` class="${clase}"` : ''}>${escaparHTML(texto)}</span>`;
}

/* ----- Parejas: «Posible movimiento de…» y «Copia en…» ----- */

const TEXTOS_PAREJA_CARPETAS = {
  movimientoDe: 'Posible movimiento de',   // Archivo nuevo; el otro ya no está (falta o salió eliminado)
  copiaEn: 'Copia en',                     // Archivo nuevo; el otro sigue en la carpeta
  movimientoA: 'Posible movimiento a'      // Archivo eliminado; el otro sigue en la carpeta
};

// Recibe un archivo; devuelve la clave con que se buscan sus posibles parejas: el mismo nombre y la misma fecha.
function claveParejaCarpetas({ nombre, modificado }) {
  return `${nombre}|${modificado}`;
}

// Recibe la foto y las novedades guardadas; devuelve los archivos
// que pueden ser la pareja de otro, por clave: los de la foto (con «falta» si no llegó en la última revisión
// completa) y los eliminados (que ya no están en la foto). Sin fecha no hay pareja posible.
function candidatosParejaCarpetas(foto, novedades) {
  const porClave = new Map();
  const apuntar = (candidato) => {
    if (!candidato.modificado) return;
    const clave = claveParejaCarpetas(candidato);
    if (!porClave.has(clave)) porClave.set(clave, []);
    if (!porClave.get(clave).some((ya) => ya.id === candidato.id)) porClave.get(clave).push(candidato);
  };
  Object.values(foto).forEach((archivo) => apuntar({ ...archivo, ya: Boolean(archivo.faltaDesde) }));
  novedades.filter((novedad) => novedad.tipo === TIPOS_NOVEDAD_CARPETAS.eliminado)
    .forEach((novedad) => apuntar({ id: novedad.idArchivo, nombre: novedad.nombre, ruta: novedad.ruta, modificado: novedad.modificado, ya: true }));
  return porClave;
}

// Recibe un archivo (id, nombre, ruta, fecha), si está eliminado, los candidatos por clave y los ids que van en una
// carpeta movida; devuelve su pareja { texto, ruta } o null. Solo si hay UN candidato con el mismo nombre y la misma
// fecha, en otra ruta: con dos o más, el panel no puede saber cuál es. Un archivo de una carpeta movida ya tiene su
// explicación: no lleva «Posible movimiento».
function parejaDeArchivoCarpetas(archivo, eliminado, candidatos, enCarpetaMovida) {
  const otros = (candidatos.get(claveParejaCarpetas(archivo)) || [])
    .filter((otro) => otro.id !== archivo.id && otro.ruta !== archivo.ruta && !(eliminado && otro.ya));
  if (otros.length !== 1) return null;
  const [otro] = otros;
  if (eliminado) return enCarpetaMovida.has(otro.id) ? null : { texto: TEXTOS_PAREJA_CARPETAS.movimientoA, ruta: otro.ruta };
  if (!otro.ya) return { texto: TEXTOS_PAREJA_CARPETAS.copiaEn, ruta: otro.ruta };
  return enCarpetaMovida.has(archivo.id) || enCarpetaMovida.has(otro.id) ? null : { texto: TEXTOS_PAREJA_CARPETAS.movimientoDe, ruta: otro.ruta };
}

// Recibe los documentos de la foto, las novedades guardadas y los archivos por revisar; devuelve un Map idArchivo →
// { texto, ruta } con la pareja de cada archivo nuevo (por revisar o «nuevo») y de cada eliminado que la tenga.
// No cambia ningún dato: el archivo nuevo sigue por revisar (el panel no puede saber si es el mismo).
function calcularParejasCarpetas(documentosFoto, novedades, pendientes) {
  const candidatos = candidatosParejaCarpetas(fotoDesdeDocumentos(documentosFoto), novedades);
  const enCarpetaMovida = new Set(agruparCarpetasMovidas(novedadesCarpetasParaEnsenar(novedades))
    .flatMap((linea) => linea.idsArchivo || []));
  const parejas = new Map();
  const mirar = (archivo, eliminado) => {
    const pareja = parejaDeArchivoCarpetas(archivo, eliminado, candidatos, enCarpetaMovida);
    if (pareja) parejas.set(archivo.id, pareja);
  };
  pendientes.forEach((pendiente) => mirar({ ...pendiente, id: pendiente.idArchivo }, false));
  novedades.filter((novedad) => novedad.tipo === TIPOS_NOVEDAD_CARPETAS.nuevo).forEach((novedad) => mirar({ ...novedad, id: novedad.idArchivo }, false));
  novedades.filter((novedad) => novedad.tipo === TIPOS_NOVEDAD_CARPETAS.eliminado).forEach((novedad) => mirar({ ...novedad, id: novedad.idArchivo }, true));
  return parejas;
}

// Recibe una pareja (o null) y la carpeta principal del grupo de la fila; devuelve lo que va en la primera línea: en
// azul, con la «i» (es información), el texto y la carpeta del otro archivo. Como en las filas, si está en la misma
// carpeta principal no se repite («Copia en Unidad 1»); si está en otra, la ruta entera. '' sin pareja.
function htmlParejaCarpetas(pareja, carpetaPrincipal) {
  if (!pareja) return '';
  const carpeta = pareja.ruta.includes('/') ? pareja.ruta.slice(0, pareja.ruta.lastIndexOf('/')) : CARPETA_RAIZ_DEL_AULA;
  return `<span class="pareja-carpetas">${ICONO_INFO}${escaparHTML(`${pareja.texto} ${sinCarpetaPrincipal(carpeta, carpetaPrincipal)}`)}</span>`;
}

// Recibe una pareja (o null); devuelve su línea de «Detalles», con la ruta completa del otro archivo.
function htmlDetalleParejaCarpetas(pareja) {
  return pareja ? htmlLineaDetalleCarpetas(`${pareja.texto}: ${pareja.ruta}`, 'pareja-carpetas-ruta') : '';
}

/* ----- Tarjeta «Por revisar» ----- */

const CLAVE_TARJETA_POR_REVISAR = 'por-revisar-carpetas';   // data-plegable
const CLAVE_TITULO_POR_REVISAR = 'titulo-por-revisar-carpetas';
const AYUDA_POR_REVISAR = 'Archivos nuevos en la carpeta. Siguen aquí hasta que marques «Revisado» (por ejemplo, cuando los descargues).';
const TEXTO_NADA_POR_REVISAR = 'Nada por revisar.';
const TEXTO_YA_NO_ESTA = 'ya no está en la carpeta';
const CLAVE_MARCAR_TODOS_CARPETAS = 'marcar-todos-carpetas';
// claveFocoVisible: el elemento al que el panel acaba de llevar el foco tras marcar o deshacer. Tras un clic de ratón el
// navegador no dibuja el recuadro de foco en un foco puesto por código (:focus-visible no se cumple), y parecía que no
// había pasado nada; ese elemento lleva la clase «foco-visible», que dibuja el mismo recuadro mientras tiene el foco.
// Se recuerda entre repintados; no se guarda.
const estadoPendientesCarpetas = { claveFocoVisible: null };

// Recibe la clave de foco a la que va a ir el foco; la apunta como destino y como «foco que se ve» (ver arriba).
function llevarFocoVisibleA(clave) {
  claveFocoPendiente = clave;
  estadoPendientesCarpetas.claveFocoVisible = clave;
}

// Recibe una clave de foco; devuelve « foco-visible» si es la del último destino (para añadirla a class), o ''.
function claseFocoVisibleCarpetas(clave) {
  return estadoPendientesCarpetas.claveFocoVisible === clave ? ' foco-visible' : '';
}

// Recibe el id de un documento por revisar; devuelve la clave de foco de su casilla.
function claveCasillaPendiente(id) {
  return `revisado-carpetas-${id}`;
}

// Aviso de «Por revisar» plegada. Sin el número: ya lo dice el contador de al lado («45 45 archivos…», v30)
const AVISO_PLEGADA_POR_REVISAR = 'Hay archivos sin revisar';

// Recibe los documentos por revisar; devuelve los ids de archivo que ya tienen documento (revisados o no): su
// «nuevo» no se repite en las novedades (está en «Por revisar», o ya se revisó).
function idsArchivoConPendiente(pendientes) {
  return new Set(pendientes.map((pendiente) => pendiente.idArchivo));
}

// Recibe un documento por revisar; devuelve su <li>: la subcarpeta y el nombre, «ya no está en la carpeta» si se borró
// (a la vista: pide atención), «Detalles» (cuándo se detectó, la ruta y la fecha del archivo, que puede ser antigua
// aunque el archivo sea nuevo) y la casilla.
function htmlLineaPendienteCarpetas(pendiente, parejas = new Map()) {
  const id = escaparHTML(pendiente.id);
  const fechaArchivo = formatearMomentoEnMadrid(pendiente.modificado);
  const pareja = parejas.get(pendiente.idArchivo);
  return `
      <li class="pendiente-carpetas" data-busqueda="${escaparHTML(textoBuscableCarpetas(pendiente.nombre, pendiente.ruta))}">
        <div class="pendiente-carpetas-texto">
          ${htmlTituloFilaCarpetas(pendiente)}
          ${pendiente.ausenteDesde ? `<span class="aviso-cabecera pendiente-carpetas-ausente">${ICONO_AVISO}${TEXTO_YA_NO_ESTA}</span>` : ''}
          ${htmlParejaCarpetas(pareja, pendiente.asignatura)}
          ${htmlDetalleCarpetas(`pendiente-${pendiente.id}`, pendiente.nombre, [
            htmlLineaDetalleCarpetas(`Detectado el ${formatearMomentoEnMadrid(pendiente.detectadoEl)}`, 'pendiente-carpetas-detectado'),
            htmlLineaDetalleCarpetas(pendiente.ruta, 'novedad-carpetas-ruta'),
            fechaArchivo && htmlLineaDetalleCarpetas(`Fecha del archivo: ${fechaArchivo}`),
            htmlDetalleParejaCarpetas(pareja)])}
        </div>
        <label class="casilla pendiente-carpetas-check">
          <input type="checkbox" data-pendiente-carpetas="${id}" data-clave-foco="${escaparHTML(claveCasillaPendiente(pendiente.id))}"${
            claseFocoVisibleCarpetas(claveCasillaPendiente(pendiente.id)) ? ' class="foco-visible"' : ''}
            aria-label="Revisado: ${escaparHTML(pendiente.nombre)}">
          <span aria-hidden="true">Revisado</span>
        </label>
      </li>`;
}

// Recibe la lista por revisar (ya ordenada: lo detectado más reciente arriba); devuelve sus grupos por carpeta. Primero
// el grupo con lo detectado más recientemente (lo último que ha subido el profesor es lo primero que se busca); si
// empatan, por orden alfabético; «(raíz)» siempre el último. Dentro, el orden de la lista.
function gruposPorRevisar(lista) {
  const masReciente = ([, elementos]) => elementos.map((pendiente) => pendiente.detectadoEl).sort().pop();
  return agruparPorCarpetaPrincipal(lista).sort((a, b) => (a[0] === CARPETA_RAIZ_DEL_AULA) - (b[0] === CARPETA_RAIZ_DEL_AULA)
    || masReciente(b).localeCompare(masReciente(a)) || compararCarpetasConRaizAlFinal(a, b));
}

// Recibe los documentos por revisar; devuelve la tarjeta «Por revisar» (plegable, cerrada por defecto): en la cabecera
// el título (el destino del foco desde Hoy y tras marcar todos) y el contador; dentro, «Marcar los N como revisados» y
// los grupos. Un grupo se abre solo si el foco tiene que volver a una de sus casillas (al deshacer).
function htmlPorRevisarCarpetas(pendientes, parejas = new Map()) {
  const lista = pendientesCarpetasPorRevisar(pendientes);
  const aviso = lista.length ? ` data-aviso-plegada="${AVISO_PLEGADA_POR_REVISAR}"` : '';
  const grupos = gruposPorRevisar(lista).map(([carpeta, deLaCarpeta]) => htmlGrupoCarpetas(
    claveGrupoCarpetas(GRUPO_POR_REVISAR, carpeta), carpeta,
    `<ul class="lista-pendientes-carpetas">${deLaCarpeta.map((pendiente) => htmlLineaPendienteCarpetas(pendiente, parejas)).join('')}</ul>`, deLaCarpeta.length,
    deLaCarpeta.some((pendiente) => claveFocoPendiente === claveCasillaPendiente(pendiente.id)))).join('');
  const contenido = lista.length ? `
      <div class="botones">
        <button type="button" class="boton${claseFocoVisibleCarpetas(CLAVE_MARCAR_TODOS_CARPETAS)}" data-accion="marcar-todos-carpetas"
          data-clave-foco="${CLAVE_MARCAR_TODOS_CARPETAS}">${escaparHTML(textoMarcarTodos(lista.length))}</button>
      </div>
      <div class="grupos-carpetas">${grupos}</div>` : `<p class="apagado" id="nada-por-revisar">${TEXTO_NADA_POR_REVISAR}</p>`;
  return `
    <section class="tarjeta" aria-labelledby="${CLAVE_TITULO_POR_REVISAR}" data-plegable="${CLAVE_TARJETA_POR_REVISAR}"${aviso}>
      <div class="tarjeta-cabecera">
        <h2 id="${CLAVE_TITULO_POR_REVISAR}" tabindex="-1" data-clave-foco="${CLAVE_TITULO_POR_REVISAR}"${
          claseFocoVisibleCarpetas(CLAVE_TITULO_POR_REVISAR) ? ' class="foco-visible"' : ''}>Por revisar</h2>
        <span class="contador-texto">${lista.length}</span>
      </div>
      <p class="apagado">${escaparHTML(AYUDA_POR_REVISAR)}</p>
      ${contenido}
    </section>`;
}

// Recibe cuántos hay; devuelve el texto del botón que los marca todos («Marcar el archivo…» con uno).
function textoMarcarTodos(cuantos) {
  return cuantos === 1 ? 'Marcar el archivo como revisado' : `Marcar los ${cuantos} como revisados`;
}

// Recibe los datos; devuelve el aviso de lo alto de Hoy «Archivos por revisar: N», con enlace a la tarjeta ('' si no
// hay ninguno). Va arriba, con los avisos de las secciones: en la tarjeta de resumen de Estudios, al final de Hoy,
// quedaba por debajo de lo que se ve sin desplazarse y no se veía (prueba real de la v24).
function htmlAvisoHoyPorRevisar(datos) {
  const cuantos = pendientesCarpetasPorRevisar(datos.pendientesCarpetas || []).length;
  if (!cuantos) return '';
  return `
    <section class="aviso aviso-por-revisar" aria-label="Carpetas del aula">
      ${ICONO_AVISO}
      <p><a href="#estudios/fuentes" data-accion="ir-a-por-revisar" id="enlace-por-revisar">Archivos por revisar: ${cuantos}</a></p>
    </section>`;
}

/* ----- Tarjeta «Novedades en las carpetas» ----- */

const TEXTO_MARCAR_VISTAS = 'Marcar como visto';
// Buscando, el botón sigue marcando todas las novedades (también las que no salen): lo dice
const TEXTO_MARCAR_VISTAS_BUSCANDO = 'Marcar todas como vistas';
const INFO_PLEGADA_CARPETAS = 'Hay novedades sin ver';           // En azul: es información, no pide atención (M-07)
const AVISO_PLEGADA_REVISION_CARPETAS = 'Falló la revisión de carpetas';
const TIPO_LINEA_CARPETA_MOVIDA = 'carpeta';                      // Las líneas que juntan una carpeta movida
// Las tres categorías, en este orden. Renombrado, movido y carpeta movida son cambios de un archivo que ya existía:
// van en «Modificados», con su explicación en la fila
const CATEGORIAS_NOVEDADES_CARPETAS = [
  { titulo: 'Nuevos', tipos: [TIPOS_NOVEDAD_CARPETAS.nuevo] },
  { titulo: 'Modificados', tipos: [TIPOS_NOVEDAD_CARPETAS.modificado, TIPOS_NOVEDAD_CARPETAS.renombrado, TIPOS_NOVEDAD_CARPETAS.movido, TIPO_LINEA_CARPETA_MOVIDA] },
  { titulo: 'Eliminados', tipos: [TIPOS_NOVEDAD_CARPETAS.eliminado] }
];

// Recibe una línea de la tarjeta (una novedad o una carpeta movida); devuelve su <li>: en la primera línea el tipo
// (un chip: en «Modificados» hay varios), la subcarpeta y el nombre; lo demás, en «Detalles».
function htmlLineaNovedadCarpetas(linea, parejas = new Map()) {
  if (linea.tipo === TIPO_LINEA_CARPETA_MOVIDA) {
    // Como en las demás filas, sin repetir la carpeta principal (la dice el grupo); las rutas completas, en «Detalles»
    const texto = `Carpeta renombrada o movida: ${sinCarpetaPrincipal(linea.de, linea.asignatura)} → ${sinCarpetaPrincipal(linea.a, linea.asignatura)} (${linea.archivos} archivos)`;
    return `
      <li class="novedad-carpetas" data-busqueda="${escaparHTML(textoBuscableCarpetas(linea.de, linea.a))}">
        <span class="fila-carpetas-primera"><span class="chip">carpeta</span> <span class="fila-carpetas-titulo">${escaparHTML(texto)}</span></span>
        ${htmlDetalleCarpetas(`carpeta-${linea.de}→${linea.a}`, texto, [
          htmlLineaDetalleCarpetas(linea.a, 'novedad-carpetas-ruta'),
          htmlLineaDetalleCarpetas(`Fecha del archivo más reciente: ${formatearMomentoEnMadrid(linea.fecha)}`),
          htmlLineaDetalleCarpetas(`Antes en ${linea.de}`)])}
      </li>`;
  }
  const anterior = linea.tipo === TIPOS_NOVEDAD_CARPETAS.renombrado && linea.nombreAnterior ? `Antes «${linea.nombreAnterior}»`
    : linea.tipo === TIPOS_NOVEDAD_CARPETAS.movido && linea.rutaAnterior ? `Antes en ${linea.rutaAnterior}` : '';
  // Lo eliminado no se «detecta»: se dice cuándo se vio que ya no estaba
  const cuando = linea.tipo === TIPOS_NOVEDAD_CARPETAS.eliminado ? 'Ya no estaba el' : 'Detectado el';
  const fechaArchivo = formatearMomentoEnMadrid(linea.modificado);
  const pareja = parejas.get(linea.idArchivo);
  return `
      <li class="novedad-carpetas" data-busqueda="${escaparHTML(textoBuscableCarpetas(linea.nombre, linea.ruta))}">
        <span class="fila-carpetas-primera"><span class="chip">${escaparHTML(linea.tipo)}</span> ${htmlTituloFilaCarpetas(linea)}</span>
        ${htmlParejaCarpetas(pareja, linea.asignatura)}
        ${htmlDetalleCarpetas(`novedad-${linea.id}`, linea.nombre, [
          linea.detectadaEl && htmlLineaDetalleCarpetas(`${cuando} ${formatearMomentoEnMadrid(linea.detectadaEl)}`),
          htmlLineaDetalleCarpetas(linea.ruta, 'novedad-carpetas-ruta'),
          fechaArchivo && htmlLineaDetalleCarpetas(`Fecha del archivo: ${fechaArchivo}`),
          anterior && htmlLineaDetalleCarpetas(anterior),
          htmlDetalleParejaCarpetas(pareja)])}
      </li>`;
}

// Recibe una línea; devuelve el momento con que se ordena: la carpeta movida, su archivo más reciente; lo eliminado,
// cuándo se vio que faltaba; lo demás, la fecha del archivo.
function momentoDeLineaNovedad(linea) {
  if (linea.tipo === TIPO_LINEA_CARPETA_MOVIDA) return linea.fecha || '';
  if (linea.tipo === TIPOS_NOVEDAD_CARPETAS.eliminado) return linea.detectadaEl || '';
  return linea.modificado || linea.detectadaEl || '';
}

// Recibe las líneas; devuelve las categorías con su título y número («Modificados (4)»); la que está vacía no sale.
// Dentro, los grupos por orden alfabético de carpeta, para que cada carpeta esté siempre en su sitio («(raíz)» la
// última), y en cada grupo lo más reciente arriba.
function htmlCategoriasNovedades(lineas, parejas = new Map()) {
  return CATEGORIAS_NOVEDADES_CARPETAS.map(({ titulo, tipos }) => {
    const deLaCategoria = lineas.filter((linea) => tipos.includes(linea.tipo));
    if (!deLaCategoria.length) return '';
    const grupos = agruparPorCarpetaPrincipal(deLaCategoria).sort(compararCarpetasConRaizAlFinal).map(([carpeta, deLaCarpeta]) => {
      const ordenadas = [...deLaCarpeta].sort((a, b) => momentoDeLineaNovedad(b).localeCompare(momentoDeLineaNovedad(a)));
      return htmlGrupoCarpetas(claveGrupoCarpetas(titulo, carpeta), carpeta,
        `<ul class="lista-novedades-carpetas">${ordenadas.map((linea) => htmlLineaNovedadCarpetas(linea, parejas)).join('')}</ul>`, ordenadas.length);
    }).join('');
    return `
      <h3 class="categoria-novedades-carpetas">${escaparHTML(titulo)} ${htmlCuantosCarpetas(deLaCategoria.length)}</h3>
      <div class="grupos-carpetas">${grupos}</div>`;
  }).join('');
}

// Recibe los ajustes; devuelve cuándo fue la última revisión completa (la de cada sincronización pide «modificado
// después de» y no trae los archivos con fecha antigua: esos llegan con la completa). '' si no ha habido ninguna.
function htmlUltimaRevisionCompleta(ajustes) {
  const cuando = formatearMomentoEnMadrid(ajustes[AJUSTE_CARPETAS_REVISION_COMPLETA]);
  return cuando ? `<p class="apagado" id="carpetas-ultima-revision-completa">Última revisión completa: ${escaparHTML(cuando)} (hora de Madrid). ${escaparHTML(NOTA_REVISION_COMPLETA)}</p>` : '';
}

// Recibe las novedades guardadas, los ajustes y los archivos por revisar; devuelve la tarjeta «Novedades en las
// carpetas» (plegable, cerrada por defecto). El «nuevo» de un archivo que tiene su línea por revisar no se repite aquí.
// En la cabecera, siempre a la vista: el contador (solo las novedades: lo por revisar tiene su tarjeta; en azul, porque
// es información, como su aviso plegado; el naranja queda para el de «Por revisar»), lo que no se
// ha podido situar y, si falta, el nombre. Plegada, dice en azul que hay novedades sin ver y avisa en naranja del fallo.
function htmlNovedadesCarpetas(novedades, ajustes, pendientes = [], parejas = new Map()) {
  const carpetaAula = String(ajustes.carpetaAula || '').trim();
  const conPendiente = idsArchivoConPendiente(pendientes);
  const lineas = agruparCarpetasMovidas(novedadesCarpetasParaEnsenar(novedades)
    .filter((novedad) => !(novedad.tipo === TIPOS_NOVEDAD_CARPETAS.nuevo && conPendiente.has(novedad.idArchivo))));
  const sinRuta = Number(ajustes[AJUSTE_CARPETAS_SIN_RUTA]) || 0;
  const aviso = ajustes[AJUSTE_AVISO_CARPETAS] ? ` data-aviso-plegada="${escaparHTML(AVISO_PLEGADA_REVISION_CARPETAS)}"` : '';
  const info = lineas.length ? ` data-info-plegada="${escaparHTML(INFO_PLEGADA_CARPETAS)}"` : '';
  const cabecera = [
    `<h2 id="titulo-novedades-carpetas">Novedades en las carpetas</h2>`,
    `<span class="contador-texto contador-info">${lineas.length}</span>`,
    sinRuta > 0 ? `<span class="aviso-cabecera" id="carpetas-sin-ruta">${ICONO_AVISO}${sinRuta} ${sinRuta === 1 ? 'archivo no se ha podido situar' : 'archivos no se han podido situar'} en una carpeta</span>` : '',
    carpetaAula ? '' : `<span class="apagado" id="carpetas-sin-nombre">${escaparHTML(MOTIVO_SIN_CARPETA_AULA)}</span>`
  ].join('');
  const porRevisar = pendientesCarpetasPorRevisar(pendientes).length;
  const fotoInicial = carpetaAula && novedades.length === 0 && porRevisar === 0 && ajustes[AJUSTE_CARPETAS_FOTO_INICIAL]
    ? `<p class="apagado" id="carpetas-foto-inicial">Foto inicial hecha el ${escaparHTML(formatearMomentoEnMadrid(ajustes[AJUSTE_CARPETAS_FOTO_INICIAL]))}. Las novedades saldrán a partir de ahora.</p>` : '';
  const botones = carpetaAula ? `
      <div class="botones">
        ${lineas.length ? `<button type="button" class="boton" data-accion="marcar-carpetas-vistas" data-clave-foco="marcar-carpetas-vistas">${TEXTO_MARCAR_VISTAS}</button>` : ''}
        <button type="button" class="boton${claseFocoVisibleCarpetas('revision-completa-carpetas')}" data-accion="revision-completa-carpetas" data-clave-foco="revision-completa-carpetas"
          aria-describedby="ayuda-revision-completa"${atributoBotonDeLectura()}>Revisión completa</button>
      </div>
      <p class="apagado" id="ayuda-revision-completa">${escaparHTML(AYUDA_REVISION_COMPLETA)}</p>${htmlUltimaRevisionCompleta(ajustes)}` : '<p class="apagado">Escríbelo en <a href="#ajustes/fuentes">Ajustes › Fuentes y copias</a> («Carpeta del aula»).</p>';
  return `
    <section class="tarjeta" aria-labelledby="titulo-novedades-carpetas" data-plegable="novedades-carpetas"${aviso}${info}>
      <div class="tarjeta-cabecera">${cabecera}</div>
      <p class="apagado">Archivos nuevos, modificados, renombrados, movidos o eliminados en la carpeta del aula (OneDrive). Solo se mira el nombre, la ruta y la fecha: no se abre ningún archivo.</p>
      ${fotoInicial}
      ${lineas.length ? htmlCategoriasNovedades(lineas, parejas) : (carpetaAula && !fotoInicial ? '<p class="apagado">No hay novedades sin ver.</p>' : '')}
      ${botones}
    </section>`;
}

// Recibe las novedades, los ajustes, los archivos por revisar y los documentos de la foto; devuelve las dos tarjetas
// de las carpetas, seguidas: primero el buscador y «Por revisar» (los dos solo con carpeta del aula: sin ella,
// Estudios se ve como antes) y luego «Novedades». Las parejas se calculan una vez para las dos.
function htmlTarjetasCarpetas(novedades, ajustes, pendientes = [], documentosFoto = []) {
  const carpetaAula = String(ajustes.carpetaAula || '').trim();
  const parejas = calcularParejasCarpetas(documentosFoto, novedades, pendientesCarpetasPorRevisar(pendientes));
  return `${carpetaAula ? htmlBuscadorCarpetas() + htmlPorRevisarCarpetas(pendientes, parejas) : ''}${htmlNovedadesCarpetas(novedades, ajustes, pendientes, parejas)}`;
}

/* ----- Buscador ----- */

const CLAVE_TARJETA_NOVEDADES = 'novedades-carpetas';                                  // data-plegable
const TARJETAS_DEL_BUSCADOR = [CLAVE_TARJETA_POR_REVISAR, CLAVE_TARJETA_NOVEDADES];
const ID_CAMPO_BUSCAR_CARPETAS = 'buscar-carpetas';
const AYUDA_BUSCAR_CARPETAS = 'Busca en el nombre y en la ruta de los archivos de las dos tarjetas de abajo, sin distinguir mayúsculas ni tildes.';
// texto: lo escrito en el campo. abiertasPorLaBusqueda: las tarjetas que estaban plegadas y se han abierto solas por
// tener resultados; al vaciar el campo (o quedarse sin resultados) vuelven a como estaban. Solo en memoria.
const estadoBuscadorCarpetas = { texto: '', abiertasPorLaBusqueda: new Set() };

// Recibe un texto; lo devuelve en minúscula, sin tildes y sin espacios a los lados («Matemáticas» → «matematicas»).
// normalize('NFD') separa cada letra de su tilde y el replace quita las tildes sueltas.
function textoSinTildes(texto) {
  return String(texto ?? '').toLocaleLowerCase('es').normalize('NFD').replace(/[\u0300-\u036f]/g, '').trim();
}

// Recibe las partes de un archivo en las que se busca (el nombre y la ruta completa); devuelve el texto con que se
// compara (va en data-busqueda). La ruta lleva la carpeta principal: buscar una asignatura encuentra sus archivos
// aunque la fila ya no la diga.
function textoBuscableCarpetas(...partes) {
  return textoSinTildes(partes.filter(Boolean).join(' '));
}

// Recibe el texto buscable de un archivo; devuelve si sale con lo escrito en el buscador (con el campo vacío, sí).
function coincideConBusquedaCarpetas(buscable) {
  const buscado = textoSinTildes(estadoBuscadorCarpetas.texto);
  return !buscado || buscable.includes(buscado);
}

// Devuelve el buscador: el campo con su etiqueta y su ayuda, y la línea que dice cuántos hay (role="status": el
// lector de pantalla la lee al cambiar, sin mover el foco).
function htmlBuscadorCarpetas() {
  return `
    <section class="tarjeta buscador-carpetas" aria-label="Buscar en las carpetas">
      <div class="campo">
        <label for="${ID_CAMPO_BUSCAR_CARPETAS}">Buscar en las carpetas</label>
        <input type="search" id="${ID_CAMPO_BUSCAR_CARPETAS}" data-clave-foco="${ID_CAMPO_BUSCAR_CARPETAS}" autocomplete="off"
          value="${escaparHTML(estadoBuscadorCarpetas.texto)}" aria-describedby="ayuda-buscar-carpetas">
        <span class="ayuda" id="ayuda-buscar-carpetas">${escaparHTML(AYUDA_BUSCAR_CARPETAS)}</span>
      </div>
      <p class="resultados-busqueda-carpetas" id="resultados-busqueda-carpetas" role="status"></p>
    </section>`;
}

// Recibe cuántos archivos salen; devuelve la línea de resultados («Ningún resultado», «1 resultado», «3 resultados»).
function describirResultadosCarpetas(cuantos) {
  if (!cuantos) return 'Ningún resultado';
  return `${cuantos} ${cuantos === 1 ? 'resultado' : 'resultados'}`;
}

// Recibe cuántos se han encontrado por revisar; devuelve el texto del botón que los marca («Marcar los N encontrados…»).
function textoMarcarEncontrados(cuantos) {
  return cuantos === 1 ? 'Marcar el archivo encontrado como revisado' : `Marcar los ${cuantos} encontrados como revisados`;
}

// Recibe una tarjeta y si se está buscando; oculta las filas que no salen, los grupos que se quedan sin ninguna y las
// categorías sin grupos. Buscando, los grupos con resultados se abren; sin buscar, vuelven a como los dejaste (no se
// toca lo que se recuerda de ellos). Devuelve cuántas filas salen.
function filtrarTarjetaCarpetas(tarjeta, buscando) {
  buscarTodos('li[data-busqueda]', tarjeta).forEach((fila) => { fila.hidden = !coincideConBusquedaCarpetas(fila.dataset.busqueda); });
  for (const grupo of buscarTodos('details.grupo-carpetas', tarjeta)) {
    const salen = buscarTodos('li[data-busqueda]:not([hidden])', grupo).length;
    grupo.hidden = buscando && !salen;
    grupo.open = buscando ? salen > 0 : gruposCarpetasAbiertos.has(grupo.dataset.grupoCarpetas);
  }
  for (const grupos of buscarTodos('.grupos-carpetas', tarjeta)) {
    const vacia = buscando && !buscar(':scope > details.grupo-carpetas:not([hidden])', grupos);
    grupos.hidden = vacia;
    const titulo = grupos.previousElementSibling;
    if (titulo && titulo.matches('h3.categoria-novedades-carpetas')) {
      titulo.hidden = vacia;
      ponerCuantosCarpetas(titulo, grupos, buscando);
    }
  }
  buscarTodos('details.grupo-carpetas', tarjeta).forEach((grupo) => ponerCuantosCarpetas(buscar('summary', grupo), grupo, buscando));
  return buscarTodos('li[data-busqueda]:not([hidden])', tarjeta).length;
}

// Recibe un título (de grupo o de categoría), dónde están sus filas y si se está buscando; pone su número: buscando,
// lo encontrado y el total («(1 de 3)»); sin buscar, el total («(3)»).
function ponerCuantosCarpetas(titulo, dondeEstanLasFilas, buscando) {
  const cuantos = buscar('.cuantos-carpetas', titulo);
  if (!cuantos) return;
  const salen = buscarTodos('li[data-busqueda]:not([hidden])', dondeEstanLasFilas).length;
  cuantos.textContent = buscando ? `(${salen} de ${cuantos.dataset.total})` : `(${cuantos.dataset.total})`;
}

// Recibe una tarjeta y si tiene resultados de la búsqueda; si estaba plegada y los tiene, la abre solo por ahora (lo
// guardado no cambia); si se abrió así y ya no los tiene (o se vació el campo), vuelve a como estaba.
function abrirTarjetaSegunBusqueda(tarjeta, conResultados) {
  const clave = tarjeta.dataset.plegable;
  if (conResultados && tarjeta.classList.contains('tarjeta-plegada')) {
    estadoBuscadorCarpetas.abiertasPorLaBusqueda.add(clave);
    abrirTarjetaQueContiene(buscar('h2', tarjeta));
  } else if (!conResultados && estadoBuscadorCarpetas.abiertasPorLaBusqueda.delete(clave)) {
    volverAlPlegadoGuardado(tarjeta);
  }
}

// Recibe la tarjeta «Por revisar» y si se está buscando; pone el botón de marcar: buscando, «Marcar los N
// encontrados…» (oculto si no se encuentra ninguno); sin buscar, «Marcar los N…» con todos.
function actualizarBotonMarcarCarpetas(tarjeta, buscando) {
  const boton = tarjeta && buscar('[data-accion="marcar-todos-carpetas"]', tarjeta);
  if (!boton) return;
  const salen = buscarTodos('li[data-busqueda]:not([hidden])', tarjeta).length;
  boton.textContent = buscando ? textoMarcarEncontrados(salen) : textoMarcarTodos(buscarTodos('li[data-busqueda]', tarjeta).length);
  boton.hidden = buscando && !salen;
}

// Recibe dónde buscar (la página recién pintada, o el documento al escribir); aplica lo escrito en el buscador a las
// dos tarjetas y dice cuántos hay. Sin buscador (sin carpeta del aula), olvida la búsqueda.
function aplicarBusquedaCarpetas(contenedor = document) {
  const tarjetas = TARJETAS_DEL_BUSCADOR.map((clave) => buscar(`section[data-plegable="${clave}"]`, contenedor)).filter(Boolean);
  const campo = buscar(`#${ID_CAMPO_BUSCAR_CARPETAS}`, contenedor);
  if (!campo) estadoBuscadorCarpetas.texto = '';
  // Tras un repintado el campo es nuevo y, al devolverle el foco, el cursor saldría al principio: se deja al final
  else if (campo !== document.activeElement) campo.setSelectionRange(campo.value.length, campo.value.length);
  const buscando = Boolean(textoSinTildes(estadoBuscadorCarpetas.texto));
  let salen = 0;
  for (const tarjeta of tarjetas) {
    const enTarjeta = filtrarTarjetaCarpetas(tarjeta, buscando);
    salen += enTarjeta;
    abrirTarjetaSegunBusqueda(tarjeta, buscando && enTarjeta > 0);
  }
  actualizarBotonMarcarCarpetas(buscar(`section[data-plegable="${CLAVE_TARJETA_POR_REVISAR}"]`, contenedor), buscando);
  const marcarVistas = buscar('[data-accion="marcar-carpetas-vistas"]', contenedor);
  if (marcarVistas) marcarVistas.textContent = buscando ? TEXTO_MARCAR_VISTAS_BUSCANDO : TEXTO_MARCAR_VISTAS;
  const resultados = buscar('#resultados-busqueda-carpetas', contenedor);
  if (resultados) resultados.textContent = buscando ? describirResultadosCarpetas(salen) : '';
}

// Recibe el campo; apunta lo escrito y filtra en la página, sin repintar (el foco y el cursor se quedan donde están).
function alEscribirBusquedaCarpetas(campo) {
  estadoBuscadorCarpetas.texto = campo.value;
  aplicarBusquedaCarpetas();
}

/* ----- Acciones ----- */

// Recibe la casilla que se va a marcar; devuelve la clave de foco a la que tiene que ir el foco después: la casilla
// siguiente del mismo grupo (la que ocupará su sitio), la anterior si era la última, el <summary> del grupo siguiente
// (o del anterior, si era el último) si el grupo se queda vacío y, si no queda ningún grupo, el título «Por revisar».
// Nunca el cuerpo de la página.
function destinoDelFocoTrasMarcar(casilla) {
  const grupo = casilla.closest('details.grupo-carpetas');
  if (!grupo) return CLAVE_TITULO_POR_REVISAR;
  const casillas = buscarTodos('input[data-pendiente-carpetas]', grupo);
  const posicion = casillas.indexOf(casilla);
  const vecina = casillas[posicion + 1] || casillas[posicion - 1];
  if (vecina) return vecina.dataset.claveFoco;
  const grupos = buscarTodos(':scope > details.grupo-carpetas', grupo.parentElement);
  const otro = grupos[grupos.indexOf(grupo) + 1] || grupos[grupos.indexOf(grupo) - 1];
  return otro ? buscar('summary', otro).dataset.claveFoco : CLAVE_TITULO_POR_REVISAR;
}

// Recibe la casilla marcada; marca el archivo como revisado y ofrece «Deshacer» (ver destinoDelFocoTrasMarcar). Al
// deshacer, el foco vuelve a su casilla, y su grupo se abre si estaba plegado.
async function alMarcarPendienteCarpetas(casilla) {
  llevarFocoVisibleA(destinoDelFocoTrasMarcar(casilla));
  const id = casilla.dataset.pendienteCarpetas;
  const nombre = (await store.get(COLECCION_PENDIENTES_CARPETAS, id) || {}).nombre || '';
  await marcarPendienteCarpetasRevisado(id);
  mostrarNotificacion(`«${nombre}» revisado.`, {
    texto: 'Deshacer',
    alPulsar: async () => {
      llevarFocoVisibleA(claveCasillaPendiente(id));
      await deshacerPendienteCarpetasRevisado(id);
      mostrarNotificacion(`«${nombre}» vuelve a estar por revisar.`);
    }
  });
}

// «Marcar los N como revisados»: marca todos los que están por revisar (también los de los grupos plegados) y ofrece
// «Deshacer», que devuelve exactamente esos. Buscando, es «Marcar los N encontrados…» y marca solo los que salen con
// la búsqueda (el botón no puede marcar lo que no ves). El foco va al título «Por revisar» (la lista desaparece) y,
// al deshacer, a este botón, que vuelve a salir.
async function marcarTodosLosPendientesCarpetas() {
  const ids = pendientesCarpetasPorRevisar(await store.list(COLECCION_PENDIENTES_CARPETAS))
    .filter((pendiente) => coincideConBusquedaCarpetas(textoBuscableCarpetas(pendiente.nombre, pendiente.ruta)))
    .map((pendiente) => pendiente.id);
  if (!ids.length) return;
  const ahora = obtenerMomentoActual();
  llevarFocoVisibleA(CLAVE_TITULO_POR_REVISAR);
  await marcarPendientesCarpetasRevisados(ids, ahora);
  mostrarNotificacion(`${ids.length} ${ids.length === 1 ? 'archivo revisado' : 'archivos revisados'}.`, {
    texto: 'Deshacer',
    alPulsar: async () => {
      llevarFocoVisibleA(CLAVE_MARCAR_TODOS_CARPETAS);
      const devueltos = await deshacerPendientesCarpetasRevisados(ids, ahora);
      mostrarNotificacion(`${devueltos} ${devueltos === 1 ? 'archivo vuelve' : 'archivos vuelven'} a estar por revisar.`);
    }
  });
}

// Recibe el <summary> de un grupo por carpeta; apunta si queda abierto.
function alternarGrupoCarpetas(resumen) {
  apuntarSiQuedaAbierto(resumen, gruposCarpetasAbiertos, resumen.parentElement.dataset.grupoCarpetas);
}

// Recibe el <summary> de un «Detalles»; apunta si queda abierto.
function alternarDetalleCarpetas(resumen) {
  apuntarSiQuedaAbierto(resumen, detallesCarpetasAbiertos, resumen.parentElement.dataset.detalleCarpetas);
}

// Enganche alCerrarDesplegables: recibe lo que se ha cerrado (una tarjeta plegada o un grupo); olvida los grupos y los
// «Detalles» de dentro, que el núcleo acaba de cerrar, para que un repintado no los vuelva a abrir.
function olvidarDesplegablesCarpetasDentro(contenedor) {
  buscarTodos('details[data-grupo-carpetas]', contenedor).forEach((grupo) => gruposCarpetasAbiertos.delete(grupo.dataset.grupoCarpetas));
  buscarTodos('details[data-detalle-carpetas]', contenedor)
    .forEach((detalle) => detallesCarpetasAbiertos.delete(detalle.dataset.detalleCarpetas));
}

// Enganche alAbrirTarjeta: recibe la tarjeta abierta con su flecha. Si es una de las del buscador, vuelve a aplicar la
// búsqueda en ella: con texto escrito, se abren los grupos con resultados; sin él, salen como se recuerdan (cerrados).
function alAbrirTarjetaCarpetas(tarjeta) {
  if (!TARJETAS_DEL_BUSCADOR.includes(tarjeta.dataset.plegable)) return;
  filtrarTarjetaCarpetas(tarjeta, Boolean(textoSinTildes(estadoBuscadorCarpetas.texto)));
}

registrarAcciones({
  'marcar-todos-carpetas': () => marcarTodosLosPendientesCarpetas(),
  'alternar-grupo-carpetas': alternarGrupoCarpetas,
  'alternar-detalle-carpetas': alternarDetalleCarpetas,
  // El enlace de Hoy sigue a #estudios/fuentes; antes se pide que el foco vaya al título «Por revisar» (abre la tarjeta)
  'ir-a-por-revisar': () => llevarFocoVisibleA(CLAVE_TITULO_POR_REVISAR)
});
registrarEntrada(`#${ID_CAMPO_BUSCAR_CARPETAS}`, alEscribirBusquedaCarpetas);
registrarCambio('input[data-pendiente-carpetas]', (casilla) => {
  if (casilla.checked) alMarcarPendienteCarpetas(casilla);
});
