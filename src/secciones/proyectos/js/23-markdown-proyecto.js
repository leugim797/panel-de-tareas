/* =====================================================================
   ROADMAP.md Y DIARIO.md de cada proyecto
   Se generan siempre a partir de los datos (no se guarda una copia aparte).
   Formato de cada paso en ROADMAP.md:
     - [x] Texto del paso (para el AAAA-MM-DD) (hecho el AAAA-MM-DD) (añadido el AAAA-MM-DD)
   Los paréntesis finales son opcionales. Los descartados van en «## Descartados».
   Al importar, los pasos se emparejan por su texto (si se repite, por orden de aparición).
   ===================================================================== */
const NOMBRE_ROADMAP = 'ROADMAP.md';
const NOMBRE_DIARIO = 'DIARIO.md';
const TITULO_DESCARTADOS = '## Descartados';
const MOTIVO_QUITADO_ROADMAP = 'Quitado del ROADMAP.md';
// Paréntesis finales que el panel entiende, y en qué campo del paso se guardan
const ETIQUETAS_FECHA_PASO = [
  { campo: 'fecha', texto: 'para el' },
  { campo: 'fechaHecho', texto: 'hecho el' },
  { campo: 'añadidoEl', texto: 'añadido el' }
];
// «- [ ] texto» o «- [x] texto» (la x puede ser mayúscula)
const PATRON_LINEA_PASO = /^\s*[-*]\s+\[( |x|X)\]\s+(.+?)\s*$/;
// Un paréntesis final con fecha: « (hecho el 2026-10-21)»
const PATRON_FECHA_FINAL = /\s+\((para el|hecho el|añadido el) (\d{4}-\d{2}-\d{2})\)$/;
// Cabecera de una entrada del diario: «## 2026-10-29»
const PATRON_CABECERA_DIARIO = /^##\s+(\d{4}-\d{2}-\d{2})\s*$/;

// Recibe un proyecto y sus pasos (ordenados); devuelve el texto de ROADMAP.md.
function generarRoadmap(proyecto, pasos) {
  const lineas = [`# Hoja de ruta · ${proyecto.nombre}`, ''];
  if (proyecto.descripcion) lineas.push(proyecto.descripcion, '');
  const vigentes = pasosVigentes(pasos);
  if (vigentes.length === 0) lineas.push('_Sin pasos todavía._');
  for (const paso of vigentes) {
    const fechas = ETIQUETAS_FECHA_PASO
      .filter(({ campo }) => paso[campo])
      .map(({ campo, texto }) => ` (${texto} ${paso[campo]})`).join('');
    lineas.push(`- [${paso.hecho ? 'x' : ' '}] ${paso.texto}${fechas}`);
  }
  const descartados = pasos.filter((paso) => paso.descartado);
  if (descartados.length > 0) {
    lineas.push('', TITULO_DESCARTADOS, '');
    for (const paso of descartados) {
      lineas.push(`- ~~${paso.texto}~~ (descartado el ${paso.descartadoEl})${paso.motivo ? ` · ${paso.motivo}` : ''}`);
    }
  }
  return lineas.join('\n') + '\n';
}

// Recibe el texto de un ROADMAP.md y devuelve los pasos de la lista principal (no los descartados)
// como [{ texto, hecho, fecha?, fechaHecho? }], en el orden del fichero.
function leerRoadmap(texto) {
  const pasos = [];
  for (const linea of texto.split('\n')) {
    if (linea.trim() === TITULO_DESCARTADOS) break;  // Los descartados no se importan
    const coincidencia = linea.match(PATRON_LINEA_PASO);
    if (!coincidencia) continue;
    let resto = coincidencia[2];
    const paso = { hecho: coincidencia[1].toLowerCase() === 'x' };
    // Se quitan del final los paréntesis con fecha («(para el …)», «(hecho el …)»…), uno a uno
    let fechaFinal = resto.match(PATRON_FECHA_FINAL);
    while (fechaFinal) {
      const etiqueta = ETIQUETAS_FECHA_PASO.find((opcion) => opcion.texto === fechaFinal[1]);
      paso[etiqueta.campo] = fechaFinal[2];
      resto = resto.slice(0, fechaFinal.index);
      fechaFinal = resto.match(PATRON_FECHA_FINAL);
    }
    paso.texto = resto.trim();
    if (paso.texto) pasos.push(paso);
  }
  return pasos;
}

// Recibe un texto de paso y devuelve la clave para emparejarlo (sin espacios de más ni mayúsculas).
function claveDePaso(texto) {
  return normalizarNombre(texto).replace(/\s+/g, ' ');
}

// Recibe los pasos vigentes del panel (ordenados) y los leídos del fichero; devuelve qué cambiaría:
// { nuevos: [pasos del fichero], cambios: [{ paso, hecho, fechaHecho }], yaNoEstan: [pasos del panel] }.
// Los textos repetidos se emparejan por orden de aparición: el 1.º del fichero con el 1.º del panel…
function compararRoadmap(vigentes, leidos) {
  // Para cada texto, la cola de pasos del panel con ese texto, en orden
  const colaPorTexto = new Map();
  for (const paso of vigentes) {
    const clave = claveDePaso(paso.texto);
    if (!colaPorTexto.has(clave)) colaPorTexto.set(clave, []);
    colaPorTexto.get(clave).push(paso);
  }
  const nuevos = [];
  const cambios = [];
  const emparejados = new Set();
  for (const leido of leidos) {
    const cola = colaPorTexto.get(claveDePaso(leido.texto)) || [];
    const paso = cola.shift();  // Saca el primero de la cola: así cada paso del panel se usa una sola vez
    if (!paso) {
      nuevos.push(leido);
      continue;
    }
    emparejados.add(paso.id);
    if (Boolean(paso.hecho) !== leido.hecho) cambios.push({ paso, hecho: leido.hecho, fechaHecho: leido.fechaHecho || null });
  }
  const yaNoEstan = vigentes.filter((paso) => !emparejados.has(paso.id));
  return { nuevos, cambios, yaNoEstan };
}

// Recibe el id del proyecto, lo que devolvió compararRoadmap y hoy; aplica los cambios.
// Los que ya no están se descartan con el motivo «Quitado del ROADMAP.md» (nunca se borran).
async function aplicarImportacionRoadmap(proyectoId, { nuevos, cambios, yaNoEstan }, hoy = obtenerHoy()) {
  for (const { paso, hecho, fechaHecho } of cambios) await marcarPaso(paso.id, hecho, hoy, fechaHecho);
  for (const paso of yaNoEstan) await descartarPaso(paso.id, MOTIVO_QUITADO_ROADMAP, hoy);
  for (const leido of nuevos) {
    await anadirPaso(proyectoId, { texto: leido.texto, fecha: leido.fecha || null, hecho: leido.hecho, fechaHecho: leido.fechaHecho || null }, hoy);
  }
}

// Recibe un proyecto y sus entradas del diario; devuelve el texto de DIARIO.md (de la más reciente a la más antigua).
function generarDiario(proyecto, entradas) {
  const lineas = [`# Diario · ${proyecto.nombre}`, ''];
  if (entradas.length === 0) lineas.push('_Sin entradas todavía._', '');
  for (const entrada of entradas) lineas.push(`## ${entrada.fecha}`, '', entrada.texto, '');
  return lineas.join('\n');
}

// Recibe el texto de un DIARIO.md y devuelve sus entradas [{ fecha, texto }].
function leerDiario(texto) {
  const entradas = [];
  let actual = null;
  for (const linea of texto.split('\n')) {
    const cabecera = linea.match(PATRON_CABECERA_DIARIO);
    if (cabecera) {
      actual = { fecha: cabecera[1], lineas: [] };
      entradas.push(actual);
    } else if (actual) {
      actual.lineas.push(linea);
    }
  }
  return entradas
    .map(({ fecha, lineas }) => ({ fecha, texto: lineas.join('\n').trim() }))
    .filter((entrada) => entrada.texto);
}

// Recibe las entradas que ya hay y las leídas del fichero; devuelve solo las nuevas
// (misma fecha y mismo texto = ya está).
function entradasNuevasDelDiario(existentes, leidas) {
  const yaEstan = new Set(existentes.map((entrada) => `${entrada.fecha}|${claveDePaso(entrada.texto)}`));
  return leidas.filter((entrada) => !yaEstan.has(`${entrada.fecha}|${claveDePaso(entrada.texto)}`));
}
