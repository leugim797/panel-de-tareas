/* =====================================================================
   HOGAR: platos, menú de la semana y lista de la compra
   Hueco del menú (comida o cena de un día): null = sin planear,
   { platoId } = un plato de «Mis platos», { texto, nuevo } = escrito a mano.
   ===================================================================== */

// Recibe un nombre y la lista de platos; devuelve el plato activo (no retirado) con ese nombre, o null.
function buscarPlatoPorNombre(nombre, platos) {
  return platos.find((plato) => !plato.retirado && normalizarNombre(plato.nombre) === normalizarNombre(nombre)) || null;
}

// Recibe un nombre y una lista opcional de ingredientes; crea el plato en «Mis platos» y lo devuelve.
// Si había uno retirado con ese nombre, lo recupera (sumando los ingredientes nuevos) en vez de duplicarlo.
// Lanza un error si el nombre está vacío o ya hay un plato activo con ese nombre.
async function crearPlato(nombre, ingredientes = []) {
  const limpio = String(nombre).trim();
  if (!limpio) throw new Error('Escribe el nombre del plato.');
  const platos = await store.list(COLECCION_PLATOS);
  if (buscarPlatoPorNombre(limpio, platos)) throw new Error(`Ya tienes «${limpio}» en tus platos.`);
  const retirado = platos.find((plato) => plato.retirado && normalizarNombre(plato.nombre) === normalizarNombre(limpio));
  if (retirado) {
    const recuperado = { ...retirado, retirado: false, ingredientes: separarPorComas([...retirado.ingredientes, ...ingredientes].join(',')) };
    await store.set(COLECCION_PLATOS, recuperado.id, recuperado);
    return recuperado;
  }
  const plato = { id: crearIdUnico(), nombre: limpio, ingredientes: separarPorComas(ingredientes.join(',')), retirado: false };
  await store.set(COLECCION_PLATOS, plato.id, plato);
  return plato;
}

// Recibe el id de un plato y un ingrediente; lo añade si no estaba. Devuelve true si se añadió.
async function anadirIngredienteAPlato(platoId, ingrediente) {
  const plato = await store.get(COLECCION_PLATOS, platoId);
  const limpio = String(ingrediente).trim();
  if (!plato || !limpio) return false;
  if (plato.ingredientes.some((ya) => normalizarNombre(ya) === normalizarNombre(limpio))) return false;
  await store.set(COLECCION_PLATOS, platoId, { ...plato, ingredientes: [...plato.ingredientes, limpio] });
  return true;
}

// Recibe el id de un plato y un ingrediente; lo quita del plato.
async function quitarIngredienteDePlato(platoId, ingrediente) {
  const plato = await store.get(COLECCION_PLATOS, platoId);
  if (!plato) return;
  const ingredientes = plato.ingredientes.filter((ya) => normalizarNombre(ya) !== normalizarNombre(ingrediente));
  await store.set(COLECCION_PLATOS, platoId, { ...plato, ingredientes });
}

// Recibe el id de un plato y true/false; lo retira de «Mis platos» o lo recupera.
// Retirar no borra: los menús de semanas pasadas siguen enseñando su nombre.
async function cambiarPlatoRetirado(platoId, retirado) {
  const plato = await store.get(COLECCION_PLATOS, platoId);
  if (plato) await store.set(COLECCION_PLATOS, platoId, { ...plato, retirado });
}

// Recibe un documento del menú; lo guarda o, si se ha quedado sin nada planeado, lo borra (no se guardan días vacíos).
async function guardarDiaMenu(dia) {
  if (COMIDAS_DEL_DIA.every(({ id }) => !dia[id])) await store.remove(COLECCION_MENU, dia.id);
  else await store.set(COLECCION_MENU, dia.id, dia);
}

// Recibe dos huecos del menú (o null); devuelve true si son el mismo (los dos sin planear, o el mismo contenido).
function mismoHuecoMenu(uno, otro) {
  return textoCanonico(uno || null) === textoCanonico(otro || null);
}

// Recibe el id de un plato retirado y hoy (día de Madrid); lo borra para siempre. Antes, cada hueco del menú que lo usa:
// - de días pasados o de hoy pasa a texto con su nombre ({ texto, nuevo: false }): el histórico conserva el nombre;
// - de días futuros se vacía: el menú de las semanas que vienen no enseña un plato que ya no existe.
// Solo los menús lo usan (la compra guarda texto y los ingredientes van dentro del plato). Devuelve lo necesario para
// deshacerlo ({ plato, huecos: [{ fecha, comida, antes, queda }] }) o null si el plato no existe o no está retirado.
async function borrarPlatoParaSiempre(platoId, hoy = obtenerHoyEnMadrid()) {
  const plato = await store.get(COLECCION_PLATOS, platoId);
  if (!plato || !plato.retirado) return null;
  const huecos = [];
  await ejecutarEnLote(async () => {
    for (const dia of await store.list(COLECCION_MENU)) {
      const cambiado = { ...dia };
      let loUsa = false;
      for (const { id: comida } of COMIDAS_DEL_DIA) {
        if (!dia[comida] || dia[comida].platoId !== platoId) continue;
        const queda = dia.id <= hoy ? { texto: plato.nombre, nuevo: false } : null;   // Hoy cuenta como pasado
        huecos.push({ fecha: dia.id, comida, antes: dia[comida], queda });
        cambiado[comida] = queda;
        loUsa = true;
      }
      if (loUsa) await guardarDiaMenu(cambiado);
    }
    await store.remove(COLECCION_PLATOS, platoId);
  });
  return { plato, huecos };
}

// Recibe lo que devolvió borrarPlatoParaSiempre y lo deshace: el plato vuelve con su mismo id y cada hueco que cambió
// el borrado vuelve a apuntar a él, pero solo si sigue como lo dejó el borrado (el texto exacto en los días pasados y
// de hoy; vacío en los futuros). Un hueco que hayas cambiado entre tanto no se toca.
async function deshacerBorradoDePlato({ plato, huecos }) {
  await ejecutarEnLote(async () => {
    await store.set(COLECCION_PLATOS, plato.id, plato);
    for (const { fecha, comida, antes, queda } of huecos) {
      const dia = await leerDiaMenu(fecha);
      if (!mismoHuecoMenu(dia[comida], queda)) continue;
      await guardarDiaMenu({ ...dia, [comida]: antes });
    }
  });
}

// Recibe un hueco del menú y los platos por id; devuelve el nombre a mostrar ('' si está sin planear).
function nombreDeHueco(hueco, platosPorId) {
  if (!hueco) return '';
  if (hueco.platoId) return platosPorId[hueco.platoId] ? platosPorId[hueco.platoId].nombre : 'Plato borrado';
  return hueco.texto;
}

// Recibe el texto escrito en «Otro plato…» y los platos; devuelve el hueco que le corresponde:
// si coincide con un plato de «Mis platos», ese plato; si no, un plato nuevo por decidir.
function crearHuecoDesdeTexto(texto, platos) {
  const existente = buscarPlatoPorNombre(texto, platos);
  return existente ? { platoId: existente.id } : { texto: String(texto).trim(), nuevo: true };
}

// Recibe una fecha y devuelve el documento del menú de ese día (vacío si no hay nada planeado).
async function leerDiaMenu(fecha) {
  return (await store.get(COLECCION_MENU, fecha)) || { id: fecha, fecha, comida: null, cena: null };
}

// Recibe una fecha, 'comida' o 'cena' y el hueco nuevo (o null); lo guarda.
// Si el día se queda sin nada planeado, se borra su documento para no guardar días vacíos.
async function guardarHuecoMenu(fecha, comida, hueco) {
  const dia = await leerDiaMenu(fecha);
  dia[comida] = hueco;
  await guardarDiaMenu(dia);
}

// Recibe los documentos del menú y las fechas de una semana; devuelve un objeto fecha → documento de ese día.
function menuDeLaSemana(documentos, semana) {
  const porFecha = {};
  for (const documento of documentos) {
    if (semana.includes(documento.fecha)) porFecha[documento.fecha] = documento;
  }
  return porFecha;
}

// Recibe los documentos del menú y una semana; devuelve los platos nuevos sin decidir (sin repetir nombres).
function platosNuevosPorDecidir(documentos, semana) {
  const menu = menuDeLaSemana(documentos, semana);
  const nuevos = [];
  for (const fecha of semana) {
    for (const { id } of COMIDAS_DEL_DIA) {
      const hueco = menu[fecha] && menu[fecha][id];
      if (hueco && hueco.nuevo && !nuevos.some((ya) => normalizarNombre(ya) === normalizarNombre(hueco.texto))) nuevos.push(hueco.texto);
    }
  }
  return nuevos;
}

// Recibe una semana y hoy; devuelve true si ya toca decidir sus platos nuevos (desde su día de revisión de Hogar en adelante).
function tocaDecidirPlatosNuevos(semana, hoy) {
  return hoy >= fechaDelDiaEnSemana(semana, valorAjuste('diaRevisionHogar'));
}

// Recibe el texto de un plato nuevo, la semana y la decisión ('anadir' | 'descartar').
// «anadir»: crea el plato y sus huecos de esa semana pasan a apuntar a él.
// «descartar»: el texto se queda en el menú, pero ya no se pregunta más (nuevo: false).
async function decidirPlatoNuevo(texto, semana, decision) {
  let huecoFinal = { texto, nuevo: false };
  if (decision === 'anadir') {
    const plato = buscarPlatoPorNombre(texto, await store.list(COLECCION_PLATOS)) || await crearPlato(texto);
    huecoFinal = { platoId: plato.id };
  }
  const menu = menuDeLaSemana(await store.list(COLECCION_MENU), semana);
  for (const fecha of semana) {
    for (const { id } of COMIDAS_DEL_DIA) {
      const hueco = menu[fecha] && menu[fecha][id];
      if (hueco && hueco.nuevo && normalizarNombre(hueco.texto) === normalizarNombre(texto)) {
        await guardarHuecoMenu(fecha, id, huecoFinal);
      }
    }
  }
}

// Recibe una semana; copia en sus huecos vacíos lo de la semana anterior (sin pisar lo que ya hay).
// Los platos nuevos copiados no vuelven a preguntar (nuevo: false). Devuelve cuántos huecos se rellenaron.
async function copiarSemanaPasada(semana) {
  const semanaPasada = semana.map((fecha) => sumarDias(fecha, -DIAS_POR_SEMANA));
  const documentos = await store.list(COLECCION_MENU);
  const actual = menuDeLaSemana(documentos, semana);
  const anterior = menuDeLaSemana(documentos, semanaPasada);
  let rellenados = 0;
  for (let posicion = 0; posicion < DIAS_POR_SEMANA; posicion++) {
    for (const { id } of COMIDAS_DEL_DIA) {
      const ocupado = actual[semana[posicion]] && actual[semana[posicion]][id];
      const origen = anterior[semanaPasada[posicion]] && anterior[semanaPasada[posicion]][id];
      if (ocupado || !origen) continue;
      const copia = origen.platoId ? { platoId: origen.platoId } : { texto: origen.texto, nuevo: false };
      await guardarHuecoMenu(semana[posicion], id, copia);
      rellenados++;
    }
  }
  return rellenados;
}

// Recibe una semana y borra todo lo planeado en ella.
async function limpiarSemana(semana) {
  for (const fecha of semana) await store.remove(COLECCION_MENU, fecha);
}

// Recibe los documentos del menú y una semana; devuelve cuántos huecos tienen plato.
function contarPlatosApuntados(documentos, semana) {
  const menu = menuDeLaSemana(documentos, semana);
  return semana.reduce((total, fecha) =>
    total + COMIDAS_DEL_DIA.filter(({ id }) => menu[fecha] && menu[fecha][id]).length, 0);
}

// Recibe un texto y lo añade a la lista de la compra (se permiten repetidos). Devuelve el artículo o null si está vacío.
async function anadirACompra(texto) {
  const limpio = String(texto).trim();
  if (!limpio) return null;
  const articulo = { id: crearIdUnico(), texto: limpio, marcado: false };
  await store.set(COLECCION_COMPRA, articulo.id, articulo);
  return articulo;
}

// Recibe un nombre y los artículos de la compra; devuelve true si ya está en la lista.
function estaEnLaCompra(nombre, articulos) {
  return articulos.some((articulo) => normalizarNombre(articulo.texto) === normalizarNombre(nombre));
}

// Recibe el id de un artículo y lo marca o desmarca.
async function alternarArticuloCompra(articuloId) {
  const articulo = await store.get(COLECCION_COMPRA, articuloId);
  if (articulo) await store.set(COLECCION_COMPRA, articuloId, { ...articulo, marcado: !articulo.marcado });
}

// Recibe el id de un artículo y lo quita de la lista.
async function quitarDeCompra(articuloId) {
  await store.remove(COLECCION_COMPRA, articuloId);
}

// Recibe los artículos y devuelve el texto para pegar en Keep: un artículo por línea.
function textoDeLaCompra(articulos) {
  return articulos.map((articulo) => articulo.texto).join('\n');
}

// Vacía la lista de la compra entera, o solo lo marcado si se pide { soloMarcados: true }.
async function vaciarCompra({ soloMarcados = false } = {}) {
  for (const articulo of await store.list(COLECCION_COMPRA)) {
    if (!soloMarcados || articulo.marcado) await store.remove(COLECCION_COMPRA, articulo.id);
  }
}

/* =====================================================================
   COPIAS ANTIGUAS: lo de Hogar en la versión 1 → 2
   (importes en céntimos, fijos con mes y menú por huecos)
   ===================================================================== */

// Recibe un ingreso, gasto o plantilla; si tiene el importe antiguo en euros, lo pasa a céntimos.
// Si ya está en céntimos lo deja igual (así convertir dos veces no estropea nada).
function convertirImporteAntiguo(documento) {
  if (typeof documento.importe !== 'number' || 'importeCentimos' in documento) return documento;
  const { importe, ...resto } = documento;
  return { ...resto, importeCentimos: Math.round(importe * CENTIMOS_POR_EURO) };
}

// Recibe un hueco del menú antiguo (id de plato, texto o null), si era nuevo y los ids de los platos;
// devuelve el hueco en el formato actual.
function convertirHuecoAntiguo(valor, eraNuevo, idsDePlatos) {
  if (valor === null || valor === undefined) return null;
  if (typeof valor === 'object') return valor;  // Ya estaba convertido
  return idsDePlatos.has(valor) ? { platoId: valor } : { texto: valor, nuevo: Boolean(eraNuevo) };
}

// Versión 1 → 2: importes en céntimos, fijos con mes y menú por huecos.
function convertirDeVersion1A2(convertidas) {
  for (const nombre of [COLECCION_INGRESOS, COLECCION_GASTOS, COLECCION_PLANTILLAS_FIJOS]) {
    convertidas[nombre] = (convertidas[nombre] || []).map(convertirImporteAntiguo);
  }
  // Antes los fijos solo tenían fecha; ahora pertenecen a un mes
  convertidas[COLECCION_GASTOS] = convertidas[COLECCION_GASTOS].map((gasto) =>
    gasto.tipo === TIPO_GASTO_FIJO && !gasto.mes && gasto.fecha ? { ...gasto, mes: gasto.fecha.slice(0, 7) } : gasto);
  const idsDePlatos = new Set((convertidas[COLECCION_PLATOS] || []).map((plato) => plato.id));
  convertidas[COLECCION_MENU] = (convertidas[COLECCION_MENU] || []).map(({ platoNuevo, ...dia }) => ({
    ...dia,
    comida: convertirHuecoAntiguo(dia.comida, platoNuevo, idsDePlatos),
    cena: convertirHuecoAntiguo(dia.cena, platoNuevo, idsDePlatos)
  }));
  return convertidas;
}

// Recibe las colecciones de una copia y la versión de la que se parte (un paso: de «version» a «version» + 1);
// devuelve las colecciones con lo de Hogar convertido en ese paso.
function convertirCopiaAntiguaDeHogar(convertidas, version) {
  return version === 1 ? convertirDeVersion1A2(convertidas) : convertidas;
}
