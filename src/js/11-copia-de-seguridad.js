/* =====================================================================
   CONVERTIR DATOS ANTIGUOS (copias de versiones anteriores)
   Cada sección convierte lo suyo con copia.convertirDesdeVersion (Hogar: 1 → 2, Estudios: 2 → 3).
   ===================================================================== */

// Recibe todas las colecciones y su versión; devuelve una copia con el formato actual. Se avanza versión a versión
// (1 → 2 en todas las secciones, luego 2 → 3…) para que cada paso encuentre los datos como los dejó el anterior,
// sea cual sea el orden de las secciones en el menú.
function convertirColeccionesAVersionActual(colecciones, version) {
  if (version >= VERSION_COPIA) return colecciones;
  let convertidas = structuredClone(colecciones);
  for (let desde = version; desde < VERSION_COPIA; desde++) {
    convertidas = convertirColeccionesDeSecciones(convertidas, desde);
  }
  return convertidas;
}

// Si los datos guardados en este navegador son de una versión anterior, los convierte (una sola vez).
async function migrarDatosGuardados() {
  const { versionDatos = VERSION_COPIA_ANTIGUA } = await leerAjustes();
  if (versionDatos >= VERSION_COPIA) return;
  // En la base compartida no se convierte nunca: sus datos entran por importarCopia, que ya convierte,
  // y convertir otra vez (o desde dos dispositivos a la vez) los estropearía y repintaría la página sin parar.
  if (origenDatos === ORIGEN_CLAUDE_DB) {
    await guardarAjuste({ versionDatos: VERSION_COPIA });
    return;
  }
  if (await hayDatosGuardados()) {
    const convertidas = convertirColeccionesAVersionActual(await leerTodasLasColecciones(), versionDatos);
    await sustituirDatos(convertidas, { conservarAjustes: true });
  }
  await guardarAjuste({ versionDatos: VERSION_COPIA });
}

/* =====================================================================
   COPIA DE SEGURIDAD: exportar, importar, cargar ejemplo, borrar
   Formato de la copia: { app, version, creada, resumen: [líneas], colecciones: { nombre: [documentos] } }
   - «resumen» es el resumen legible (Markdown), una línea por elemento para que se lea bien al abrir el .json
     (M-05). Solo es para leerlo: al restaurar se usa solo «colecciones», y las copias antiguas, sin resumen, valen
     igual. No cambia VERSION_COPIA: una versión anterior del panel ignora el campo y sigue restaurando la copia.
   ===================================================================== */

// Devuelve un objeto con todas las colecciones: { tasks: [...], notas: [...], ... }. El documento de ajustes va sin
// los campos a null (null = «no está»): así no llegan ni a la página ni a la copia de seguridad.
async function leerTodasLasColecciones() {
  const colecciones = {};
  for (const nombre of COLECCIONES) colecciones[nombre] = await store.list(nombre);
  colecciones[COLECCION_AJUSTES] = colecciones[COLECCION_AJUSTES]
    .map((documento) => (documento.id === ID_AJUSTES ? documentoDeAjustes([documento]) : documento));
  return colecciones;
}

// Devuelve true si hay algún dato guardado (los ajustes no cuentan).
async function hayDatosGuardados() {
  for (const nombre of COLECCIONES) {
    if (nombre === COLECCION_AJUSTES) continue;
    const documentos = await store.list(nombre);
    if (documentos.length > 0) return true;
  }
  return false;
}

// Recibe un objeto de colecciones y sustituye por él todos los datos.
// Con conservarAjustes se mantienen la fecha de la última copia, los enlaces, etc.
// Los documentos que trae la copia se escriben encima de los que hay (set sustituye el documento entero) y solo
// se borran los que la copia ya no trae. Borrar primero y escribir después dejaba un rato el documento sin
// existir: si otro dispositivo guardaba justo entonces, lo creaba de nuevo y pisaba lo importado
// (REGISTRO_INCIDENCIAS.md · I-09).
async function sustituirDatos(colecciones, { conservarAjustes = false } = {}) {
  // En un solo lote para que la página no se repinte a mitad de la operación (con datos a medias)
  await ejecutarEnLote(async () => {
    for (const nombre of COLECCIONES) {
      if (conservarAjustes && nombre === COLECCION_AJUSTES) continue;
      const nuevos = (colecciones[nombre] || []).filter((documento) => documento && documento.id != null);
      const idsNuevos = new Set(nuevos.map((documento) => String(documento.id)));
      for (const documento of nuevos) await store.set(nombre, String(documento.id), documento);
      for (const documento of await store.list(nombre)) {
        if (!idsNuevos.has(String(documento.id))) await store.remove(nombre, documento.id);
      }
    }
  });
}

// Recibe el contenido de un fichero y lanza un error con explicación si no es una copia válida.
function validarCopia(datos) {
  if (!datos || datos.app !== NOMBRE_APP || typeof datos.colecciones !== 'object') {
    throw new Error('El fichero no es una copia del panel.');
  }
  if (datos.version > VERSION_COPIA) {
    throw new Error('La copia es de una versión más nueva del panel.');
  }
  for (const [nombre, documentos] of Object.entries(datos.colecciones)) {
    if (!Array.isArray(documentos)) throw new Error(`La colección «${nombre}» no es una lista.`);
  }
}

const TEXTO_COPIA_DESCARGADA = 'Copia descargada. Muévela a la carpeta «Copias del panel».';
const TEXTO_COPIA_NO_GUARDADA = 'No se ha guardado la copia.';
const TEXTO_COPIA_SIN_RESPUESTA = 'No he recibido respuesta a la descarga. Si la aceptaste, comprueba que el fichero se guardó.';

// Si hay una copia esperando la respuesta de la confirmación de Claude (mientras, el botón no lanza otra)
let copiaEsperandoRespuesta = false;

// Recibe si la copia está esperando respuesta; lo apunta y lo marca en el botón de descargar con aria-disabled (no
// disabled: así sigue pudiendo tener el foco, la lección de I-12).
function ponerCopiaEsperando(esperando) {
  copiaEsperandoRespuesta = esperando;
  const boton = buscar('[data-accion="exportar"]');
  if (esperando) boton.setAttribute('aria-disabled', 'true');
  else boton.removeAttribute('aria-disabled');
}

// Recibe la fecha de una copia que se aceptó después de los 3 minutos de espera; la apunta como última copia (si no
// hay otra más nueva) y avisa como siempre.
async function apuntarCopiaAceptadaTarde(fecha) {
  const { ultimaCopia } = await leerAjustes();
  if (!ultimaCopia || ultimaCopia < fecha) await guardarAjuste({ ultimaCopia: fecha });
  mostrarNotificacion(TEXTO_COPIA_DESCARGADA);
}

// «Descargar copia» del menú: el menú se cierra al pulsar una opción (como todos), así que el foco pasa al botón que
// lo abre, «Copia de seguridad», y no cae al cuerpo de la página. Recibe el botón pulsado.
function exportarCopiaDesdeElMenu(boton) {
  buscar('summary', boton.closest('details')).focus();
  return exportarCopia();
}

// Descarga la copia .json, con el resumen dentro (una sola descarga y una sola confirmación en claude.ai), y apunta
// la fecha de la última copia solo si se ha guardado. En claude.ai espera la respuesta con la barra «Esperando…»
// como mucho 3 minutos; si se acepta más tarde, la fecha se apunta entonces, y un no tardío no cambia nada.
async function exportarCopia() {
  if (copiaEsperandoRespuesta) return;   // El botón está con aria-disabled: no se abre otra confirmación
  ponerCopiaEsperando(true);
  try {
    await descargarCopia();
  } finally {
    ponerCopiaEsperando(false);
  }
}

// Hace la copia y la descarga (ver exportarCopia).
async function descargarCopia() {
  const hoy = obtenerHoy();
  const { ultimaCopia: copiaAnterior } = await leerAjustes();
  // Se apunta antes de leer para que la copia ya incluya su propia fecha
  await guardarAjuste({ ultimaCopia: hoy });
  const colecciones = await leerTodasLasColecciones();
  const copia = {
    app: NOMBRE_APP, version: VERSION_COPIA, creada: obtenerMomentoActual(),
    resumen: crearResumenMarkdown(colecciones, hoy).split('\n'),
    colecciones
  };
  // Si se acepta tarde, la fecha se apunta después de haber devuelto la de antes (nunca al revés)
  let fechaDevuelta = Promise.resolve();
  const alLlegarTarde = (guardado) => {
    if (guardado) fechaDevuelta.then(() => apuntarCopiaAceptadaTarde(hoy));
  };
  const guardada = await descargarFichero(`${PREFIJO_FICHERO_COPIA}${hoy}.json`, JSON.stringify(copia, null, 2), 'application/json',
    { esperarRespuesta: (respuesta) => esperarRespuestaDeDescarga(respuesta, { alLlegarTarde }) });
  if (guardada === true) {
    mostrarNotificacion(TEXTO_COPIA_DESCARGADA);
    return;
  }
  // Si no se ha guardado (o no ha llegado respuesta), la copia no cuenta: se deja la fecha de la última copia como estaba
  fechaDevuelta = guardarAjuste({ ultimaCopia: copiaAnterior });
  await fechaDevuelta;
  mostrarNotificacion(guardada === SIN_RESPUESTA_DE_DESCARGA ? TEXTO_COPIA_SIN_RESPUESTA : TEXTO_COPIA_NO_GUARDADA);
}

// Recibe las colecciones y la fecha; devuelve un resumen legible en Markdown (no sirve para restaurar). La copia lo
// guarda partido en líneas, en su campo «resumen».
function crearResumenMarkdown(colecciones, hoy) {
  return [
    `# Copia del panel · ${hoy}`, '',
    ...lineasMarkdownTareas(colecciones),
    ...lineasMarkdownProyectos(colecciones)
  ].join('\n');
}

// Devuelve las líneas Markdown de las tareas pendientes, agrupadas por categoría. Salen las mismas que en las listas
// (prepararColeccionesParaPintar: sin descartadas ni lo que apartan las secciones), con las marcas de las secciones.
function lineasMarkdownTareas(colecciones) {
  const nombreAsignatura = {};
  for (const asignatura of colecciones.asignaturas || []) nombreAsignatura[asignatura.id] = asignatura.nombre;
  const datos = prepararColeccionesParaPintar(colecciones);
  const pendientes = ordenarPendientes(datos.tasks);

  const lineas = ['## Tareas pendientes', ''];
  for (const categoria of CATEGORIAS) {
    const tareas = pendientes.filter((tarea) => tarea.categoria === categoria.id);
    lineas.push(`### ${categoria.nombre}`, '');
    if (tareas.length === 0) lineas.push('_Nada pendiente._');
    for (const tarea of tareas) {
      const detalles = [tarea.fecha || 'sin fecha', nombreAsignatura[tarea.asignatura], ...marcasEnResumenDeSecciones(tarea, datos)]
        .filter(Boolean).join(' · ');
      lineas.push(`- [ ] ${tarea.titulo} (${detalles})`);
    }
    lineas.push('');
  }
  return lineas;
}

// Devuelve las líneas Markdown de los proyectos con su avance (pasos hechos / pasos vigentes).
function lineasMarkdownProyectos(colecciones) {
  const proyectos = colecciones.proyectos || [];
  const lineas = ['## Proyectos', ''];
  if (proyectos.length === 0) lineas.push('_Sin proyectos._');
  for (const proyecto of proyectos) {
    const pasos = (colecciones.pasos || []).filter((paso) => paso.proyectoId === proyecto.id && !paso.descartado);
    const hechos = pasos.filter((paso) => paso.hecho).length;
    const avance = pasos.length ? Math.round((hechos / pasos.length) * 100) : 0;
    lineas.push(`- **${proyecto.nombre}** · ${proyecto.estado} · ${hechos} de ${pasos.length} pasos (${avance} %)`);
  }
  lineas.push('');
  return lineas;
}

// Antes de sustituir o borrar datos: si hay alguno, pide confirmación y ofrece descargar una copia.
// Recibe { titulo, texto, seguir (texto del botón de seguir sin copia) }. Devuelve true si se puede seguir.
async function ofrecerCopiaAntesDeSustituir({ titulo, texto, seguir }) {
  if (!(await hayDatosGuardados())) return true;
  const respuesta = await preguntarOpciones({
    titulo,
    texto: `${texto} Si quieres conservarlos, descarga antes una copia.`,
    opciones: [
      { valor: 'sin-copia', texto: seguir },
      { valor: 'con-copia', texto: 'Descargar copia y seguir', primario: true }
    ]
  });
  if (respuesta === 'con-copia') await exportarCopia();
  return respuesta !== null;
}

// Pide un fichero de copia, lo valida y, tras confirmar, sustituye los datos por los suyos.
async function importarCopia() {
  let datos;
  try {
    datos = await pedirFicheroJSON();
    if (!datos) return;
    validarCopia(datos);
  } catch (error) {
    mostrarNotificacion(`No se pudo importar: ${error.message}`);
    return;
  }
  const fechaCopia = datos.creada
    ? formatearFechaLarga(fechaAISO(new Date(datos.creada))).toLowerCase()
    : 'fecha desconocida';
  const seguir = await ofrecerCopiaAntesDeSustituir({
    titulo: 'Importar copia',
    texto: `Se sustituirán todos los datos actuales por los de la copia (${fechaCopia}). No se puede deshacer.`,
    seguir: 'Importar sin copia'
  });
  if (!seguir) return;
  // Una copia se restaura tal cual (sus fechas nunca se mueven); solo se pasa al formato actual si es antigua
  await sustituirDatos(convertirColeccionesAVersionActual(datos.colecciones, datos.version || VERSION_COPIA_ANTIGUA));
  await guardarAjuste({ versionDatos: VERSION_COPIA });
  mostrarNotificacion('Copia restaurada.');
}

// Recibe cualquier valor (objeto, lista o texto) y devuelve una copia con todas las fechas
// movidas «dias» días y todos los meses movidos «meses» meses. Se llama a sí misma
// (recursividad) para recorrer objetos y listas dentro de otros.
function desplazarFechas(valor, dias, meses) {
  if (Array.isArray(valor)) {
    return valor.map((elemento) => desplazarFechas(elemento, dias, meses));
  }
  if (valor && typeof valor === 'object') {
    const copia = {};
    for (const [clave, contenido] of Object.entries(valor)) copia[clave] = desplazarFechas(contenido, dias, meses);
    return copia;
  }
  if (typeof valor === 'string' && PATRON_FECHA.test(valor)) return sumarDias(valor, dias);
  if (typeof valor === 'string' && PATRON_MES.test(valor)) return sumarMesesAMes(valor, meses);
  return valor;
}

// Devuelve el ejemplo incrustado en la página (sin fetch: así funciona también desde file://).
async function leerFicheroEjemplo() {
  return JSON.parse(document.getElementById(ID_DATOS_EJEMPLO).textContent);
}

// Sustituye los datos por el ejemplo, con sus fechas movidas para que su «hoy» sea hoy.
async function cargarEjemplo() {
  const seguir = await ofrecerCopiaAntesDeSustituir({
    titulo: 'Cargar ejemplo',
    texto: 'Ya tienes datos guardados. El ejemplo los sustituirá por completo.',
    seguir: 'Sustituir sin copia'
  });
  if (!seguir) return;
  let datos;
  try {
    datos = await leerFicheroEjemplo();
    validarCopia(datos);
    // Solo el fichero de ejemplo lleva fechaBase; así nunca se mueven fechas de datos reales
    if (!datos.fechaBase) throw new Error('el fichero elegido no es el de ejemplo (para restaurar una copia, usa «Importar copia»).');
  } catch (error) {
    mostrarNotificacion(`No se pudo cargar el ejemplo: ${error.message}`);
    return;
  }
  const hoy = obtenerHoy();
  const dias = contarDiasEntre(datos.fechaBase, hoy);
  const meses = contarMesesEntre(datos.fechaBase, hoy);
  const colecciones = convertirColeccionesAVersionActual(datos.colecciones, datos.version || VERSION_COPIA_ANTIGUA);
  await sustituirDatos(desplazarFechas(colecciones, dias, meses), { conservarAjustes: true });
  mostrarNotificacion('Ejemplo cargado. Son datos ficticios: puedes borrarlos desde «Copia de seguridad».');
}

// Borra todos los datos (no los ajustes), tras confirmar y ofrecer una copia.
async function borrarTodosLosDatos() {
  if (!(await hayDatosGuardados())) {
    mostrarNotificacion('No hay datos que borrar.');
    return;
  }
  const seguir = await ofrecerCopiaAntesDeSustituir({
    titulo: 'Borrar todos los datos',
    texto: 'Se borrarán tareas, proyectos, hogar y estudios de este navegador (los ajustes se conservan).',
    seguir: 'Borrar sin copia'
  });
  if (!seguir) return;
  await sustituirDatos({}, { conservarAjustes: true });
  mostrarNotificacion('Datos borrados.');
}

registrarAcciones({
  'exportar': (boton) => exportarCopiaDesdeElMenu(boton),
  'importar': () => importarCopia(),
  'cargar-ejemplo': () => cargarEjemplo(),
  'borrar': () => borrarTodosLosDatos()
});
