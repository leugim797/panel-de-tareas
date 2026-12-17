/* =====================================================================
   ARCHIVOS POR REVISAR DE LAS CARPETAS DEL AULA (I-19)
   Un archivo nuevo de la carpeta del aula se queda «por revisar» hasta que
   Miguel Ángel le hace el check (normalmente porque tiene que descargarlo).
   No basta con que el panel lo haya visto, y «Marcar como visto» de las
   novedades no lo quita.

   Dos estados separados:
   - Conocido: el id del archivo está en la foto (snapshotCarpetas, en
     39-carpetas.js). Lo conocido no vuelve a salir como nuevo.
   - Revisado: lo marca él con el check (campo revisadoEl). Hasta entonces,
     pendiente.
   «Nuevo» se decide por el id, nunca por la fecha: el profesor sincroniza
   archivos con fechas antiguas que para el panel son nuevos.

   Datos (ver MODELO_DATOS.md · pendientesCarpetas): un documento por archivo,
   con id determinista (el mismo en los dos dispositivos). Todo se escribe
   campo a campo con update, como en I-16. La revisión nunca escribe revisadoEl:
   así una revisión de otro dispositivo que llega tarde no deshace un check.

   La interfaz (lo que se pinta, el check y «Marcar los N como revisados») está
   en 39c-carpetas-interfaz.js.
   ===================================================================== */

const COLECCION_PENDIENTES_CARPETAS = 'pendientesCarpetas';
// Solo en la foto inicial: lo modificado en los últimos 7 días entra como por revisar en vez de darse por conocido
// (si el profesor acaba de subir algo, que no se pierda al hacer la primera foto). Es una aproximación: la fecha del
// archivo puede ser antigua aunque sea nuevo.
const DIAS_PENDIENTES_FOTO_INICIAL = 7;
// Un revisado de hace más de 30 días se queda solo con { idArchivo, revisadoEl, ausenteDesde? }; si además su archivo
// lleva más de 30 días fuera de la carpeta, se borra (si vuelve a subirse, OneDrive le da otro id).
const DIAS_GUARDAR_PENDIENTES_REVISADOS = 30;
const CAMPOS_QUE_SE_QUITAN_AL_COMPACTAR = ['nombre', 'ruta', 'asignatura', 'modificado', 'detectadoEl'];
const MS_POR_DIA_CARPETAS = 24 * 60 * 60 * 1000;

/* ----- Datos ----- */

// Recibe el id de un archivo de OneDrive; devuelve el id de su documento por revisar (el mismo en todos los dispositivos).
function idPendienteCarpetas(idArchivo) {
  return `p-${resumirTexto(idArchivo)}`;
}

// Recibe un archivo { id, nombre, ruta, modificado } y cuándo se detectó; devuelve los campos de su documento nuevo
// (sin revisadoEl: eso solo lo escribe el check).
function camposPendienteNuevo(archivo, detectadoEl) {
  return {
    idArchivo: archivo.id, nombre: archivo.nombre, ruta: archivo.ruta, asignatura: asignaturaDeRuta(archivo.ruta),
    modificado: archivo.modificado || null, detectadoEl
  };
}

// Recibe un momento ISO y un número de días; devuelve el momento ISO de esos días antes.
function diasAntesDe(momento, dias) {
  return new Date(Date.parse(momento) - dias * MS_POR_DIA_CARPETAS).toISOString();
}

// Recibe lo que ha cambiado en una revisión buena: { primeraVez, completa, leidos, novedades, ahora, recuperados }. Devuelve la lista
// de escrituras [{ id, campos }] (update) y de borrados [id] sobre los documentos por revisar que ya hay (existentes,
// por idArchivo). Es una función pura: revisarCarpetas la aplica dentro de su lote.
// - Foto inicial: lo modificado en los últimos DIAS_PENDIENTES_FOTO_INICIAL días, si no estaba ya por revisar.
// - Nuevo: un documento nuevo; si ya había uno (por ejemplo, revisado), no se toca salvo para decir que ha vuelto.
// - Renombrado o movido: el pendiente sin revisar se queda con el nombre y la ruta nuevos.
// - Eliminado: se apunta ausenteDesde (la tarjeta dirá «ya no está en la carpeta»); nunca se borra sin el check.
// - Modificado: nada (un archivo modificado no vuelve a estar por revisar).
// - Recuperados (ids de archivos que se habían dado por eliminados y siguen ahí, I-22): se quita ausenteDesde.
// - En la revisión completa, la retención de los revisados (ver DIAS_GUARDAR_PENDIENTES_REVISADOS).
function planificarPendientesCarpetas(existentes, { primeraVez, completa, leidos, novedades, ahora, recuperados = [] }) {
  const escrituras = [];
  const borrados = [];
  const crear = (archivo) => {
    if (existentes.has(archivo.id)) return;
    escrituras.push({ id: idPendienteCarpetas(archivo.id), campos: camposPendienteNuevo(archivo, ahora) });
    existentes.set(archivo.id, { idArchivo: archivo.id });   // Dos veces en la misma revisión: una sola escritura
  };
  if (primeraVez) {
    const desde = diasAntesDe(ahora, DIAS_PENDIENTES_FOTO_INICIAL);
    for (const archivo of leidos) if (archivo.modificado && archivo.modificado >= desde) crear(archivo);
    return { escrituras, borrados };
  }
  for (const novedad of novedades) {
    const archivo = { id: novedad.idArchivo, nombre: novedad.nombre, ruta: novedad.ruta, modificado: novedad.modificado };
    const actual = existentes.get(novedad.idArchivo);
    const id = idPendienteCarpetas(novedad.idArchivo);
    if (novedad.tipo === TIPOS_NOVEDAD_CARPETAS.nuevo) {
      if (!actual) crear(archivo);
      else if (actual.ausenteDesde) escrituras.push({ id, campos: { ausenteDesde: null } });
    } else if (actual && (novedad.tipo === TIPOS_NOVEDAD_CARPETAS.renombrado || novedad.tipo === TIPOS_NOVEDAD_CARPETAS.movido)) {
      const campos = actual.revisadoEl ? {} : { nombre: archivo.nombre, ruta: archivo.ruta, asignatura: asignaturaDeRuta(archivo.ruta) };
      if (actual.ausenteDesde) campos.ausenteDesde = null;
      if (Object.keys(campos).length) escrituras.push({ id, campos });
    } else if (actual && novedad.tipo === TIPOS_NOVEDAD_CARPETAS.eliminado && !actual.ausenteDesde) {
      escrituras.push({ id, campos: { ausenteDesde: ahora } });
    }
  }
  for (const idArchivo of recuperados) {
    const actual = existentes.get(idArchivo);
    if (actual && actual.ausenteDesde) escrituras.push({ id: idPendienteCarpetas(idArchivo), campos: { ausenteDesde: null } });
  }
  if (completa) {
    const limite = diasAntesDe(ahora, DIAS_GUARDAR_PENDIENTES_REVISADOS);
    for (const actual of existentes.values()) {
      if (!actual.id || !actual.revisadoEl || actual.revisadoEl >= limite) continue;
      if (actual.ausenteDesde && actual.ausenteDesde < limite) borrados.push(actual.id);
      else if (CAMPOS_QUE_SE_QUITAN_AL_COMPACTAR.some((campo) => actual[campo] !== undefined && actual[campo] !== null)) {
        escrituras.push({ id: actual.id, campos: Object.fromEntries(CAMPOS_QUE_SE_QUITAN_AL_COMPACTAR.map((campo) => [campo, null])) });
      }
    }
  }
  return { escrituras, borrados };
}

// Recibe lo mismo que planificarPendientesCarpetas (sin existentes); lee los documentos por revisar y aplica el plan.
// Devuelve cuántos archivos han pasado a estar por revisar.
async function actualizarPendientesCarpetas(cambios) {
  const existentes = new Map((await store.list(COLECCION_PENDIENTES_CARPETAS)).map((documento) => [documento.idArchivo, documento]));
  const { escrituras, borrados } = planificarPendientesCarpetas(existentes, cambios);
  for (const { id, campos } of escrituras) await store.update(COLECCION_PENDIENTES_CARPETAS, id, campos);
  for (const id of borrados) await store.remove(COLECCION_PENDIENTES_CARPETAS, id);
  return escrituras.filter(({ campos }) => campos.detectadoEl).length;
}

/* ----- Ver, marcar y deshacer ----- */

// Recibe los documentos por revisar; devuelve los que siguen sin revisar, del detectado más reciente al más antiguo
// (la fecha del archivo no ordena: puede ser antigua aunque el archivo sea nuevo) y, a igual fecha, por nombre.
function pendientesCarpetasPorRevisar(pendientes) {
  return pendientes.filter((pendiente) => !pendiente.revisadoEl && pendiente.detectadoEl)
    .sort((a, b) => b.detectadoEl.localeCompare(a.detectadoEl) || String(a.nombre).localeCompare(String(b.nombre), 'es'));
}

// Recibe el id del documento y ahora; lo marca como revisado (solo ese campo).
async function marcarPendienteCarpetasRevisado(id, ahora = obtenerMomentoActual()) {
  await store.update(COLECCION_PENDIENTES_CARPETAS, id, { revisadoEl: ahora });
}

// Recibe el id del documento; lo vuelve a dejar por revisar (quita solo revisadoEl).
async function deshacerPendienteCarpetasRevisado(id) {
  await store.update(COLECCION_PENDIENTES_CARPETAS, id, { revisadoEl: null });
}

// Recibe los ids de los documentos y ahora; los marca todos como revisados (solo el campo revisadoEl de cada uno, en un
// lote). Devuelve los ids, para poder deshacerlo.
async function marcarPendientesCarpetasRevisados(ids, ahora = obtenerMomentoActual()) {
  await ejecutarEnLote(async () => {
    for (const id of ids) await store.update(COLECCION_PENDIENTES_CARPETAS, id, { revisadoEl: ahora });
  });
  return ids;
}

// Recibe los ids que se marcaron juntos y el momento con que se marcaron; deshace solo esos y solo si siguen con ese
// mismo revisadoEl: los que ya estaban revisados antes no estaban en la lista, y si otro dispositivo marcó uno después
// (otro momento), su check se queda. Devuelve cuántos ha devuelto a la lista.
async function deshacerPendientesCarpetasRevisados(ids, marcadoEl) {
  let devueltos = 0;
  await ejecutarEnLote(async () => {
    for (const id of ids) {
      const actual = await store.get(COLECCION_PENDIENTES_CARPETAS, id);
      if (!actual || actual.revisadoEl !== marcadoEl) continue;
      await store.update(COLECCION_PENDIENTES_CARPETAS, id, { revisadoEl: null });
      devueltos += 1;
    }
  });
  return devueltos;
}
