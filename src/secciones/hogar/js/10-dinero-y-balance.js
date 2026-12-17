/* =====================================================================
   DINERO: leer y mostrar importes
   Se guardan en céntimos enteros (1.234,56 € → 123456). Con decimales,
   0,1 + 0,2 no da exactamente 0,3 en JavaScript; con enteros no hay ese problema.
   ===================================================================== */

// Recibe un número de euros enteros y lo devuelve con puntos de miles: 1234 → «1.234».
function ponerPuntosDeMiles(euros) {
  // La expresión busca posiciones seguidas de grupos de 3 cifras hasta el final y pone un punto
  return String(euros).replace(/\B(?=(\d{3})+(?!\d))/g, '.');
}

// Recibe céntimos y devuelve el importe en formato español sin el símbolo: 123456 → «1.234,56».
function formatearImporteParaCampo(centimos) {
  const positivo = Math.abs(centimos);
  const euros = Math.floor(positivo / CENTIMOS_POR_EURO);
  const resto = positivo % CENTIMOS_POR_EURO;
  return `${centimos < 0 ? '-' : ''}${ponerPuntosDeMiles(euros)},${conDosCifras(resto)}`;
}

// Recibe céntimos y devuelve el importe para mostrar: «1.234,56 €». Con { conSigno: true }
// los positivos llevan «+» (para el balance) y los negativos «−».
function formatearImporte(centimos, { conSigno = false } = {}) {
  const signo = centimos < 0 ? '−' : conSigno && centimos > 0 ? '+' : '';
  return `${signo}${formatearImporteParaCampo(Math.abs(centimos))}${ESPACIO_SIN_SALTO}€`;
}

// Recibe lo que se ha escrito en un campo de importe y devuelve los céntimos (entero positivo),
// o null si no se entiende. Acepta «1.234,56», «1234,5», «12», «12 €» y «12.50» (un único punto
// con 1 o 2 cifras detrás se toma como decimal, por los teclados numéricos del móvil).
function leerImporte(texto) {
  const limpio = String(texto).replace(/€/g, '').replace(/\s/g, '');
  let entero;
  let decimales = '';
  if (/^\d{1,3}(\.\d{3})*(,\d{1,2})?$/.test(limpio) || /^\d+(,\d{1,2})?$/.test(limpio)) {
    [entero, decimales = ''] = limpio.split(',');
    entero = entero.replace(/\./g, '');            // Los puntos son de miles
  } else if (/^\d+\.\d{1,2}$/.test(limpio)) {
    [entero, decimales] = limpio.split('.');         // «12.50»: el punto es decimal
  } else {
    return null;
  }
  // Se trabaja con texto y enteros para no usar números con decimales
  const centimos = Number(entero) * CENTIMOS_POR_EURO + Number(decimales.padEnd(2, '0'));
  return centimos > 0 ? centimos : null;
}

/* =====================================================================
   BALANCE DEL MES
   Ingresos, Gastos y Balance cuentan solo lo cobrado y lo pagado (lo pendiente
   va aparte como «Previsto»). «Disponible para variables» es un presupuesto:
   todos los ingresos del mes menos todos los fijos, pagados o no.
   ===================================================================== */

// Recibe un mes y un día; devuelve esa fecha, sin pasarse del último día del mes (31 en febrero → 28 o 29).
function fechaDeDiaEnMes(mes, dia) {
  return `${mes}-${conDosCifras(Math.min(dia, contarDiasDelMes(mes)))}`;
}

// Recibe un mes y hoy; devuelve la fecha que se apunta al cobrar o pagar algo de ese mes:
// hoy si es ese mes; si es un mes pasado, su último día; si es futuro, el primero.
function fechaParaMarcarEnMes(mes, hoy) {
  const mesDeHoy = hoy.slice(0, 7);
  if (mes === mesDeHoy) return hoy;
  return mes < mesDeHoy ? fechaDeDiaEnMes(mes, DIA_MAXIMO) : `${mes}-01`;
}

// Recibe un mes y hoy; devuelve la fecha que se propone en el formulario: hoy si es ese mes, si no el día 1.
function fechaPorDefectoEnMes(mes, hoy) {
  return hoy.slice(0, 7) === mes ? hoy : `${mes}-01`;
}

// Recibe un ingreso y devuelve la fecha con la que se ordena: la de cobro, la prevista o el día 1.
function fechaDeIngreso(ingreso) {
  return ingreso.fecha || fechaDeDiaEnMes(ingreso.mes, ingreso.diaPrevisto || DIA_MINIMO);
}

// Recibe una lista de movimientos y devuelve la suma de sus importes en céntimos.
function sumarImportes(movimientos) {
  return movimientos.reduce((total, movimiento) => total + movimiento.importeCentimos, 0);
}

// Recibe los datos y un mes; devuelve { ingresos, fijos, variables } de ese mes.
function separarMovimientosDelMes(datos, mes) {
  return {
    ingresos: datos.ingresos.filter((ingreso) => ingreso.mes === mes),
    fijos: datos.gastos.filter((gasto) => gasto.tipo === TIPO_GASTO_FIJO && gasto.mes === mes),
    variables: datos.gastos.filter((gasto) => gasto.tipo === TIPO_GASTO_VARIABLE && gasto.fecha && gasto.fecha.slice(0, 7) === mes)
  };
}

/* ----- Repaso de la semana (aviso «Toca hoy», I-16) ----- */

// En los ajustes compartidos: el lunes de la semana en que se pulsó «Esta semana no he gastado nada». Vale para todos los
// dispositivos y solo para esa semana: la siguiente tiene otro lunes y el aviso vuelve a salir.
const AJUSTE_SEMANA_SIN_GASTOS = 'semanaSinGastosHogar';

// Recibe los gastos, el documento de ajustes y hoy; devuelve true si el balance de esta semana ya está repasado: hay un
// gasto variable con fecha de esta semana (de lunes a domingo) o se ha dicho que esta semana no se ha gastado nada.
// Los fijos y los ingresos no cuentan: los fijos se copian solos cada mes y un ingreso no es un gasto.
function balanceDeLaSemanaRepasado(gastos, ajustes, hoy) {
  const semana = calcularSemana(hoy);
  const [lunes, domingo] = [semana[0], semana[semana.length - 1]];
  if (ajustes[AJUSTE_SEMANA_SIN_GASTOS] === lunes) return true;
  return gastos.some((gasto) => gasto.tipo === TIPO_GASTO_VARIABLE && gasto.fecha >= lunes && gasto.fecha <= domingo);
}

// Recibe hoy; apunta en los ajustes compartidos que esta semana no se ha gastado nada. Devuelve lo que había antes
// (para «Deshacer»).
async function apuntarSemanaSinGastos(hoy = obtenerHoy()) {
  const anterior = (await leerAjustes())[AJUSTE_SEMANA_SIN_GASTOS] || null;
  await guardarAjuste({ [AJUSTE_SEMANA_SIN_GASTOS]: calcularSemana(hoy)[0] });
  return anterior;
}

// Recibe lo que devolvió apuntarSemanaSinGastos y lo deja como estaba.
async function deshacerSemanaSinGastos(anterior) {
  await guardarAjuste({ [AJUSTE_SEMANA_SIN_GASTOS]: anterior });
}

// Recibe lo gastado en variables y lo disponible; devuelve 'normal', 'cerca' (desde el umbral de Ajustes, 80 % por defecto) o 'pasado'.
function calcularEstadoDisponible(gastadoVariables, disponible) {
  if (gastadoVariables > disponible) return 'pasado';
  if (disponible > 0 && gastadoVariables * PORCENTAJE_COMPLETO >= disponible * valorAjuste('umbralGastoVariable')) return 'cerca';
  return 'normal';
}

// Recibe { ingresos, fijos, variables } de un mes y devuelve todas las cifras del balance.
function calcularResumenMes({ ingresos, fijos, variables }) {
  const cobrados = ingresos.filter((ingreso) => ingreso.cobrado);
  const fijosPagados = fijos.filter((gasto) => gasto.pagado);
  const ingresosCobrados = sumarImportes(cobrados);
  const gastosPagados = sumarImportes(fijosPagados) + sumarImportes(variables);
  const totalIngresos = sumarImportes(ingresos);
  const totalFijos = sumarImportes(fijos);
  const totalVariables = sumarImportes(variables);
  const disponible = totalIngresos - totalFijos;
  return {
    ingresosCobrados,
    ingresosPrevistos: totalIngresos - ingresosCobrados,
    gastosPagados,
    gastosPrevistos: totalFijos - sumarImportes(fijosPagados),
    balance: ingresosCobrados - gastosPagados,
    totalIngresos,
    totalFijos,
    totalVariables,
    disponible,
    // Sin nada disponible no tiene sentido un porcentaje
    porcentajeGastado: disponible > 0 ? Math.round((totalVariables / disponible) * PORCENTAJE_COMPLETO) : null,
    estadoDisponible: calcularEstadoDisponible(totalVariables, disponible)
  };
}

// Recibe los fijos y variables de un mes; devuelve [{ categoria, centimos }] de mayor a menor (sin las vacías).
function calcularGastoPorCategoria(fijos, variables) {
  const porCategoria = {};
  for (const gasto of [...fijos, ...variables]) {
    porCategoria[gasto.categoria] = (porCategoria[gasto.categoria] || 0) + gasto.importeCentimos;
  }
  return Object.entries(porCategoria)
    .map(([categoria, centimos]) => ({ categoria, centimos }))
    .filter(({ centimos }) => centimos > 0)
    .sort((a, b) => b.centimos - a.centimos);
}

// Recibe { ingresos, fijos, variables }; devuelve lo que ya entró o salió (cobrado, pagado y variables),
// del más reciente al más antiguo, como [{ id, coleccion, concepto, fecha, importeCentimos, tipo, categoria }].
function listarMovimientosRealizados({ ingresos, fijos, variables }) {
  const realizados = [
    ...ingresos.filter((ingreso) => ingreso.cobrado).map((ingreso) => ({ ...ingreso, coleccion: COLECCION_INGRESOS, tipo: TIPO_INGRESO, fecha: fechaDeIngreso(ingreso) })),
    ...fijos.filter((gasto) => gasto.pagado).map((gasto) => ({ ...gasto, coleccion: COLECCION_GASTOS, fecha: gasto.fecha || `${gasto.mes}-01` })),
    ...variables.map((gasto) => ({ ...gasto, coleccion: COLECCION_GASTOS }))
  ];
  return realizados.sort((a, b) => b.fecha.localeCompare(a.fecha) || a.concepto.localeCompare(b.concepto, 'es'));
}

// Recibe un mes; si es el actual o uno futuro y aún no se ha hecho, copia en él las plantillas de fijos
// (sin pagar). Nunca toca meses pasados. Apunta el mes en ajustes para no volver a copiar
// (así un fijo que se borre de ese mes no reaparece). Devuelve true si ha creado algún fijo.
async function asegurarFijosDelMes(mes, mesActual = obtenerMesActual()) {
  if (mes < mesActual) return false;
  const ajustes = await leerAjustes();
  const copiados = ajustes.mesesConFijosCopiados || [];
  if (copiados.includes(mes)) return false;
  const yaEnElMes = (await store.list(COLECCION_GASTOS)).filter((gasto) => gasto.tipo === TIPO_GASTO_FIJO && gasto.mes === mes);
  let creados = 0;
  for (const plantilla of await store.list(COLECCION_PLANTILLAS_FIJOS)) {
    // Si ese fijo ya está (por ejemplo, venía en el ejemplo), no se duplica
    if (yaEnElMes.some((gasto) => gasto.plantillaId === plantilla.id)) continue;
    await guardarFijoDesdePlantilla(plantilla, mes);
    creados++;
  }
  await guardarAjuste({ mesesConFijosCopiados: [...copiados, mes] });
  return creados > 0;
}

// Recibe una plantilla y un mes; crea en ese mes el gasto fijo correspondiente, sin pagar.
async function guardarFijoDesdePlantilla(plantilla, mes) {
  // El id sale de la plantilla y el mes (no es aleatorio): si dos dispositivos lo crean a la vez, es el mismo gasto
  const id = `fijo-${plantilla.id}-${mes}`;
  if (await store.get(COLECCION_GASTOS, id)) return;
  const gasto = {
    id, tipo: TIPO_GASTO_FIJO, mes, plantillaId: plantilla.id,
    concepto: plantilla.concepto, importeCentimos: plantilla.importeCentimos, categoria: plantilla.categoria, pagado: false
  };
  await store.set(COLECCION_GASTOS, gasto.id, gasto);
}

// Recibe los datos de un movimiento (tal como salen del formulario) y devuelve la lista de errores.
function validarMovimiento(datos) {
  const errores = [];
  if (!datos.concepto || !datos.concepto.trim()) errores.push({ campo: 'concepto', mensaje: 'Escribe un concepto.' });
  if (!Number.isInteger(datos.importeCentimos) || datos.importeCentimos <= 0) {
    errores.push({ campo: 'importe', mensaje: 'Escribe un importe mayor que 0, por ejemplo 12,50.' });
  }
  if (datos.tipo !== TIPO_INGRESO && !CATEGORIAS_GASTO.includes(datos.categoria)) {
    errores.push({ campo: 'categoria', mensaje: 'Elige una categoría.' });
  }
  if (datos.tipo === TIPO_GASTO_VARIABLE && !PATRON_FECHA.test(datos.fecha || '')) {
    errores.push({ campo: 'fecha', mensaje: 'Elige la fecha del gasto.' });
  }
  if (datos.diaPrevisto !== null && datos.diaPrevisto !== undefined
      && !(Number.isInteger(datos.diaPrevisto) && datos.diaPrevisto >= DIA_MINIMO && datos.diaPrevisto <= DIA_MAXIMO)) {
    errores.push({ campo: 'diaPrevisto', mensaje: `El día previsto va del ${DIA_MINIMO} al ${DIA_MAXIMO}.` });
  }
  return errores;
}

// Recibe un documento y le añade la nota si hay texto (si no, se la quita). Devuelve el documento.
function ponerNota(documento, nota) {
  const limpia = (nota || '').trim();
  if (limpia) documento.nota = limpia;
  else delete documento.nota;
  return documento;
}

// Recibe los datos de un movimiento nuevo { tipo, mes, concepto, importeCentimos, categoria, fecha,
// diaPrevisto, marcado, repetirCadaMes, nota } y lo guarda. Un fijo con «Se repite cada mes» crea
// además su plantilla y lo añade a los meses futuros ya creados. Devuelve el documento guardado.
async function crearMovimiento(datos, hoy = obtenerHoy()) {
  const errores = validarMovimiento(datos);
  if (errores.length > 0) throw crearErrorDeValidacion(errores);
  const base = { id: crearIdUnico(), concepto: datos.concepto.trim(), importeCentimos: datos.importeCentimos };

  if (datos.tipo === TIPO_INGRESO) {
    const ingreso = { ...base, mes: datos.mes, cobrado: Boolean(datos.marcado) };
    if (datos.diaPrevisto) ingreso.diaPrevisto = datos.diaPrevisto;
    if (ingreso.cobrado) ingreso.fecha = fechaParaMarcarEnMes(datos.mes, hoy);
    await store.set(COLECCION_INGRESOS, ingreso.id, ponerNota(ingreso, datos.nota));
    return ingreso;
  }
  if (datos.tipo === TIPO_GASTO_VARIABLE) {
    const variable = { ...base, tipo: TIPO_GASTO_VARIABLE, categoria: datos.categoria, fecha: datos.fecha, pagado: true };
    await store.set(COLECCION_GASTOS, variable.id, ponerNota(variable, datos.nota));
    return variable;
  }

  const fijo = { ...base, tipo: TIPO_GASTO_FIJO, mes: datos.mes, categoria: datos.categoria, pagado: Boolean(datos.marcado) };
  if (fijo.pagado) fijo.fecha = fechaParaMarcarEnMes(datos.mes, hoy);
  if (datos.repetirCadaMes) {
    const plantilla = { id: crearIdUnico(), concepto: fijo.concepto, importeCentimos: fijo.importeCentimos, categoria: fijo.categoria };
    await store.set(COLECCION_PLANTILLAS_FIJOS, plantilla.id, plantilla);
    fijo.plantillaId = plantilla.id;
    // Los meses futuros que ya se abrieron no volverán a copiar plantillas: se le añade a mano
    const { mesesConFijosCopiados = [] } = await leerAjustes();
    for (const mesFuturo of mesesConFijosCopiados.filter((mes) => mes > datos.mes)) await guardarFijoDesdePlantilla(plantilla, mesFuturo);
  }
  await store.set(COLECCION_GASTOS, fijo.id, ponerNota(fijo, datos.nota));
  return fijo;
}

// Recibe la colección ('ingresos' o 'gastos'), el id y hoy; marca o desmarca «Cobrado» / «Pagado».
// Al marcar se apunta la fecha del cobro o pago; al desmarcar se quita.
async function alternarMovimientoMarcado(coleccion, id, hoy = obtenerHoy()) {
  const movimiento = await store.get(coleccion, id);
  if (!movimiento) return;
  const campo = coleccion === COLECCION_INGRESOS ? 'cobrado' : 'pagado';
  const actualizado = { ...movimiento, [campo]: !movimiento[campo] };
  if (actualizado[campo]) actualizado.fecha = fechaParaMarcarEnMes(movimiento.mes, hoy);
  else delete actualizado.fecha;
  await store.set(coleccion, id, actualizado);
}

// Recibe la colección, el id, los cambios { concepto, importeCentimos, categoria, fecha, diaPrevisto, nota }
// y si se aplica a los meses siguientes. En un fijo con plantilla, «aplicarSiguientes» cambia también
// la plantilla y los fijos de meses futuros que sigan sin pagar. Devuelve el movimiento editado.
async function editarMovimiento(coleccion, id, cambios, { aplicarSiguientes = false } = {}) {
  const movimiento = await store.get(coleccion, id);
  if (!movimiento) return null;
  const tipo = coleccion === COLECCION_INGRESOS ? TIPO_INGRESO : movimiento.tipo;
  const errores = validarMovimiento({ ...movimiento, ...cambios, tipo });
  if (errores.length > 0) throw crearErrorDeValidacion(errores);

  const editado = ponerNota({ ...movimiento, concepto: cambios.concepto.trim(), importeCentimos: cambios.importeCentimos }, cambios.nota);
  if (tipo !== TIPO_INGRESO) editado.categoria = cambios.categoria;
  if (tipo === TIPO_GASTO_VARIABLE) editado.fecha = cambios.fecha;
  if (tipo === TIPO_INGRESO) {
    if (cambios.diaPrevisto) editado.diaPrevisto = cambios.diaPrevisto;
    else delete editado.diaPrevisto;
  }
  await store.set(coleccion, id, editado);

  if (tipo === TIPO_GASTO_FIJO && movimiento.plantillaId && aplicarSiguientes) {
    const datosComunes = { concepto: editado.concepto, importeCentimos: editado.importeCentimos, categoria: editado.categoria };
    const plantilla = await store.get(COLECCION_PLANTILLAS_FIJOS, movimiento.plantillaId);
    if (plantilla) await store.set(COLECCION_PLANTILLAS_FIJOS, plantilla.id, { ...plantilla, ...datosComunes });
    for (const futuro of await fijosFuturosSinPagar(movimiento)) await store.set(COLECCION_GASTOS, futuro.id, { ...futuro, ...datosComunes });
  }
  return editado;
}

// Recibe un fijo y devuelve los fijos de su misma plantilla en meses posteriores que aún no están pagados.
async function fijosFuturosSinPagar(fijo) {
  return (await store.list(COLECCION_GASTOS)).filter((gasto) =>
    gasto.tipo === TIPO_GASTO_FIJO && gasto.plantillaId === fijo.plantillaId && gasto.mes > fijo.mes && !gasto.pagado);
}

// Recibe la colección, el id y si se borra también en los meses siguientes. En un fijo con plantilla,
// «tambienSiguientes» borra la plantilla y los fijos futuros sin pagar (los pagados se quedan: son historial).
async function borrarMovimiento(coleccion, id, { tambienSiguientes = false } = {}) {
  const movimiento = await store.get(coleccion, id);
  if (!movimiento) return;
  await store.remove(coleccion, id);
  if (movimiento.tipo === TIPO_GASTO_FIJO && movimiento.plantillaId && tambienSiguientes) {
    await store.remove(COLECCION_PLANTILLAS_FIJOS, movimiento.plantillaId);
    for (const futuro of await fijosFuturosSinPagar(movimiento)) await store.remove(COLECCION_GASTOS, futuro.id);
  }
}

