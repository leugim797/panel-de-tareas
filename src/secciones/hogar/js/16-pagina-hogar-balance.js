/* ----- Página Hogar: balance del mes ----- */

// Devuelve el mes que enseña el balance.
function obtenerMesBalance() {
  return estadoHogar.mesBalance || obtenerMesActual();
}

// Recibe un mes «AAAA-MM» y devuelve solo el nombre del mes en minúscula: «octubre».
function nombreDelMes(mes) {
  return MESES[Number(mes.slice(5, 7)) - 1];
}

// Recibe la colección y el id; devuelve la clave que identifica un movimiento («gastos|g1»).
function claveMovimiento(coleccion, id) {
  return `${coleccion}|${id}`;
}

// Recibe los datos y hoy; el día de revisión de Hogar (domingo por defecto) devuelve el aviso «Toca hoy» (balance y platos
// nuevos). Lo del balance se quita en cuanto hay un gasto variable de esta semana o se pulsa «Esta semana no he gastado
// nada» (balanceDeLaSemanaRepasado); si aún quedan platos nuevos por decidir, el aviso sigue solo con eso.
function htmlAvisoRevisionHogar(datos, hoy) {
  if (!esDiaDeRevision('diaRevisionHogar', hoy)) return '';
  const nuevos = platosNuevosPorDecidir(datos.menu, calcularSemana(hoy));
  const balanceRepasado = balanceDeLaSemanaRepasado(datos.gastos, documentoDeAjustes(datos.ajustes), hoy);
  if (balanceRepasado && nuevos.length === 0) return '';
  const cuantosPlatos = nuevos.length === 1 ? 'un plato nuevo' : `${nuevos.length} platos nuevos`;
  const dia = nombreDiaDeRevision('diaRevisionHogar');
  if (balanceRepasado) {
    return htmlAvisoTocaHoy(`Hoy es ${dia}: toca decidir los platos nuevos`,
      `Hay ${cuantosPlatos} por decidir en el menú. Se puede decidir cualquier otro día.`,
      '<button type="button" class="boton boton-primario" data-accion="ir-al-menu" data-clave-foco="ir-al-menu">Ir al menú</button>');
  }
  const textoPlatos = nuevos.length === 0 ? '' : ` Hay ${cuantosPlatos} por decidir en el menú.`;
  return htmlAvisoTocaHoy(`Hoy es ${dia}: toca repasar el balance`,
    `Repasa el banco y apunta lo que falte.${textoPlatos} Movimientos y menú se pueden apuntar cualquier otro día.`,
    `<div class="botones">
          <button type="button" class="boton boton-primario" data-accion="ir-al-balance">Ir al balance</button>
          <button type="button" class="boton" data-accion="semana-sin-gastos">Esta semana no he gastado nada</button>
        </div>`);
}

// Recibe el título, el texto (sin escapar) y los botones (HTML) del aviso; devuelve el aviso «Toca hoy» de Hogar.
function htmlAvisoTocaHoy(titulo, texto, botones) {
  return `
    <section class="aviso aviso-toca-hoy" aria-labelledby="titulo-toca-hoy">
      ${ICONO_AVISO}
      <div class="aviso-contenido">
        <h2 id="titulo-toca-hoy">${escaparHTML(titulo)} <span class="etiqueta-toca-hoy">Toca hoy</span></h2>
        <p>${escaparHTML(texto)}</p>
        ${botones}
      </div>
    </section>`;
}

// «Esta semana no he gastado nada»: lo apunta para todos los dispositivos (hasta la semana siguiente) y ofrece «Deshacer».
// Si el aviso sigue por los platos nuevos, el foco pasa a su botón; si desaparece, al título de la página (si no, se
// quedaría en el cuerpo de la página, como en I-12).
async function marcarSemanaSinGastos() {
  const hoy = obtenerHoy();
  const quedanPlatos = platosNuevosPorDecidir(await store.list(COLECCION_MENU), calcularSemana(hoy)).length > 0;
  claveFocoPendiente = quedanPlatos ? 'ir-al-menu' : 'titulo-hogar';
  const anterior = await apuntarSemanaSinGastos(hoy);
  mostrarNotificacion('Apuntado: esta semana no has gastado nada.', {
    texto: 'Deshacer',
    alPulsar: async () => {
      await deshacerSemanaSinGastos(anterior);
      mostrarNotificacion('Vuelve el aviso de repasar el balance.');
    }
  });
}

// Recibe el resumen del mes; devuelve las tres cifras (ingresos, gastos y balance) con lo «Previsto» aparte.
function htmlCifrasBalance(resumen) {
  const previsto = (centimos, signo) => centimos > 0
    ? `<span class="cifra-prevista">Previsto: ${signo}${formatearImporte(centimos)}</span>` : '';
  return `
    <dl class="cifras-balance">
      <div><dt>Ingresos (cobrado)</dt><dd>${formatearImporte(resumen.ingresosCobrados)}</dd>${previsto(resumen.ingresosPrevistos, '+')}</div>
      <div><dt>Gastos (pagado)</dt><dd>${formatearImporte(resumen.gastosPagados)}</dd>${previsto(resumen.gastosPrevistos, '−')}</div>
      <div><dt>Balance (entra − sale)</dt><dd>${formatearImporte(resumen.balance, { conSigno: true })}</dd></div>
    </dl>`;
}

// Recibe un movimiento y su colección; devuelve el texto de detalle de su fila
// («Previsto el día 10», «3 nov · Suministros», «Cuenta conjunta · sin seguimiento»…).
function describirMovimiento(movimiento, coleccion) {
  const partes = [];
  if (coleccion === COLECCION_INGRESOS) {
    if (movimiento.diaPrevisto) partes.push(`Previsto el día ${movimiento.diaPrevisto}`);
    if (movimiento.cobrado && movimiento.fecha) partes.push(`cobrado el ${formatearFechaCorta(movimiento.fecha)}`);
    if (!movimiento.cobrado) partes.push('pendiente');
  } else if (movimiento.tipo === TIPO_GASTO_VARIABLE) {
    partes.push(formatearFechaCorta(movimiento.fecha), movimiento.categoria);
  } else {
    partes.push(movimiento.categoria);
    if (movimiento.categoria === CATEGORIA_CUENTA_CONJUNTA) partes.push('sin seguimiento');
    if (movimiento.pagado && movimiento.fecha) partes.push(`pagado el ${formatearFechaCorta(movimiento.fecha)}`);
    if (!movimiento.pagado) partes.push('pendiente');
  }
  if (movimiento.nota) partes.push(movimiento.nota);
  return partes.join(' · ');
}

// Recibe un ingreso o gasto y su colección; devuelve su fila (o su formulario si se está editando).
// Ingresos y fijos llevan casilla «Cobrado» / «Pagado»; los variables ya están pagados.
function htmlFilaMovimiento(movimiento, coleccion) {
  const clave = claveMovimiento(coleccion, movimiento.id);
  if (estadoHogar.movimientoEditando === clave) return htmlEditarMovimiento(movimiento, coleccion);
  const esIngreso = coleccion === COLECCION_INGRESOS;
  const marcado = esIngreso ? movimiento.cobrado : movimiento.pagado;
  const nombreMarca = esIngreso ? 'Cobrado' : 'Pagado';
  const casilla = esIngreso || movimiento.tipo === TIPO_GASTO_FIJO ? `
    <label class="casilla casilla-movimiento">
      <input type="checkbox" data-marcar-movimiento="${escaparHTML(clave)}" ${marcado ? 'checked' : ''}
        aria-label="${nombreMarca}: ${escaparHTML(movimiento.concepto)}" data-clave-foco="marcar-${escaparHTML(clave)}">
      <span aria-hidden="true">${nombreMarca}</span>
    </label>` : '';
  return `
    <li class="fila-movimiento">
      <div class="fila-movimiento-texto">
        <span class="fila-movimiento-concepto">${escaparHTML(movimiento.concepto)}</span>
        <span class="apagado">${escaparHTML(describirMovimiento(movimiento, coleccion))}</span>
      </div>
      ${casilla}
      <span class="importe">${formatearImporte(movimiento.importeCentimos)}</span>
      <button type="button" class="boton" data-accion="editar-movimiento" data-movimiento="${escaparHTML(clave)}"
        data-clave-foco="editar-${escaparHTML(clave)}" aria-label="Editar «${escaparHTML(movimiento.concepto)}»">Editar</button>
    </li>`;
}

// Recibe el prefijo de los id, el tipo, los valores actuales y si se está editando (y si el fijo tiene plantilla);
// devuelve los campos del formulario de movimientos. Cada campo dice con data-campo-tipo para qué tipos sale.
function htmlCamposMovimiento(prefijo, { tipo, valores = {}, editando = false, conPlantilla = false }) {
  const solo = (tipos) => `data-campo-tipo="${tipos}"${tipos.split(' ').includes(tipo) ? '' : ' hidden'}`;
  const campoTipo = editando
    ? `<input type="hidden" name="tipo" value="${tipo}">`
    : `<div class="campo">
        <label for="${prefijo}-tipo">Tipo</label>
        <select id="${prefijo}-tipo" name="tipo">${TIPOS_MOVIMIENTO.map((opcion) =>
          `<option value="${opcion.id}"${opcion.id === tipo ? ' selected' : ''}>${opcion.nombre}</option>`).join('')}</select>
      </div>`;
  const categorias = CATEGORIAS_GASTO.map((categoria) =>
    `<option${categoria === (valores.categoria || CATEGORIA_GASTO_POR_DEFECTO) ? ' selected' : ''}>${escaparHTML(categoria)}</option>`).join('');
  const casillasAlta = editando ? '' : `
    <label class="casilla" ${solo(TIPO_INGRESO)}><input type="checkbox" name="cobrado"><span>Ya cobrado</span></label>
    <label class="casilla" ${solo(TIPO_GASTO_FIJO)}><input type="checkbox" name="pagado"><span>Ya pagado</span></label>
    <label class="casilla" ${solo(TIPO_GASTO_FIJO)}><input type="checkbox" name="repetirCadaMes" checked>
      <span>Se repite cada mes <span class="ayuda">Se copiará sin pagar a los meses siguientes.</span></span></label>`;
  const casillaSiguientes = editando && conPlantilla ? `
    <label class="casilla"><input type="checkbox" name="aplicarSiguientes" checked>
      <span>Aplicar también a los meses siguientes <span class="ayuda">Cambia el fijo de los meses que vienen, si aún no está pagado.</span></span></label>` : '';
  return `
    ${campoTipo}
    <div class="campo">
      <label for="${prefijo}-concepto">Concepto</label>
      <input type="text" id="${prefijo}-concepto" name="concepto" value="${escaparHTML(valores.concepto || '')}" autocomplete="off"
        data-clave-foco="${prefijo}-concepto" aria-describedby="${prefijo}-error-concepto">
      <p class="error-campo" id="${prefijo}-error-concepto" data-error="concepto" hidden></p>
    </div>
    <div class="campo">
      <label for="${prefijo}-importe">Importe (€)</label>
      <input type="text" id="${prefijo}-importe" name="importe" inputmode="decimal" placeholder="0,00" autocomplete="off"
        value="${valores.importeCentimos ? formatearImporteParaCampo(valores.importeCentimos) : ''}" aria-describedby="${prefijo}-error-importe">
      <p class="error-campo" id="${prefijo}-error-importe" data-error="importe" hidden></p>
    </div>
    <div class="campo" ${solo(`${TIPO_GASTO_VARIABLE} ${TIPO_GASTO_FIJO}`)}>
      <label for="${prefijo}-categoria">Categoría</label>
      <select id="${prefijo}-categoria" name="categoria">${categorias}</select>
    </div>
    <div class="campo" ${solo(TIPO_GASTO_VARIABLE)}>
      <label for="${prefijo}-fecha">Fecha</label>
      <input type="date" id="${prefijo}-fecha" name="fecha" value="${escaparHTML(valores.fecha || '')}" aria-describedby="${prefijo}-error-fecha">
      <p class="error-campo" id="${prefijo}-error-fecha" data-error="fecha" hidden></p>
    </div>
    <div class="campo" ${solo(TIPO_INGRESO)}>
      <label for="${prefijo}-dia">Día previsto (opcional)</label>
      <input type="number" id="${prefijo}-dia" name="diaPrevisto" min="${DIA_MINIMO}" max="${DIA_MAXIMO}" inputmode="numeric"
        value="${valores.diaPrevisto || ''}" aria-describedby="${prefijo}-error-dia">
      <p class="error-campo" id="${prefijo}-error-dia" data-error="diaPrevisto" hidden></p>
    </div>
    ${casillasAlta}
    ${casillaSiguientes}
    <div class="campo">
      <label for="${prefijo}-nota">Nota (opcional)</label>
      <input type="text" id="${prefijo}-nota" name="nota" value="${escaparHTML(valores.nota || '')}" autocomplete="off">
    </div>`;
}

// Recibe un movimiento y su colección; devuelve su formulario de edición (guardar, cancelar, borrar).
function htmlEditarMovimiento(movimiento, coleccion) {
  const clave = claveMovimiento(coleccion, movimiento.id);
  const tipo = coleccion === COLECCION_INGRESOS ? TIPO_INGRESO : movimiento.tipo;
  return `
    <li class="fila-movimiento editando">
      <form class="formulario" data-formulario="editar-movimiento" data-movimiento="${escaparHTML(clave)}" novalidate>
        ${htmlCamposMovimiento(`editar-${movimiento.id}`, { tipo, valores: movimiento, editando: true, conPlantilla: Boolean(movimiento.plantillaId) })}
        <div class="botones">
          <button type="submit" class="boton boton-primario">Guardar</button>
          <button type="button" class="boton" data-accion="cancelar-editar-movimiento">Cancelar</button>
          <button type="button" class="boton" data-accion="borrar-movimiento" data-movimiento="${escaparHTML(clave)}">Borrar</button>
        </div>
      </form>
    </li>`;
}

// Recibe un título, un texto, los movimientos, su colección y la etiqueta del total; devuelve una tarjeta de lista.
function htmlTarjetaMovimientos({ titulo, texto, movimientos, coleccion, etiquetaTotal, extra = '' }) {
  const filas = movimientos.map((movimiento) => htmlFilaMovimiento(movimiento, coleccion)).join('');
  return `
    <section class="tarjeta" aria-label="${escaparHTML(titulo)}">
      <h2>${escaparHTML(titulo)}</h2>
      <p class="apagado">${escaparHTML(texto)}</p>
      <ul class="lista-movimientos">${filas || '<li class="lista-vacia">Nada apuntado este mes.</li>'}</ul>
      <p class="total-movimientos"><span>${escaparHTML(etiquetaTotal)}</span><strong>${formatearImporte(sumarImportes(movimientos))}</strong></p>
      ${extra}
    </section>`;
}

// Recibe el resumen del mes; devuelve la barra «Disponible para variables» (naranja desde el 80 %).
function htmlDisponibleVariables(resumen) {
  const { disponible, totalVariables, porcentajeGastado, estadoDisponible } = resumen;
  const ancho = porcentajeGastado === null ? (totalVariables > 0 ? PORCENTAJE_COMPLETO : 0) : Math.min(PORCENTAJE_COMPLETO, porcentajeGastado);
  let estado = porcentajeGastado === null ? 'Sin ingresos previstos para repartir.' : `Gastado el ${porcentajeGastado} %.`;
  if (estadoDisponible === 'cerca') estado += ' Cerca del límite.';
  if (estadoDisponible === 'pasado') estado = `${ICONO_AVISO}Te has pasado en ${formatearImporte(totalVariables - disponible)}.`;
  return `
    <div class="disponible estado-${estadoDisponible}">
      <p class="disponible-texto">Disponible para variables: <strong>${formatearImporte(disponible)}</strong></p>
      <div class="barra-disponible" role="progressbar" aria-label="Gastado en variables" aria-valuemin="0"
        aria-valuemax="${PORCENTAJE_COMPLETO}" aria-valuenow="${ancho}"><span style="width: ${ancho}%"></span></div>
      <p class="disponible-estado">${estado}</p>
      <p class="apagado">Ingresos − gastos fijos. La barra pasa a naranja desde el ${valorAjuste('umbralGastoVariable')} %.</p>
    </div>`;
}

// Recibe el gasto por categoría de este mes y del anterior y el nombre del mes anterior; devuelve la tarjeta con barras azules.
function htmlGastoPorCategoria(categorias, categoriasAnteriores, nombreMesAnterior) {
  const maximo = Math.max(1, ...categorias.map(({ centimos }) => centimos));
  const anteriorPorCategoria = Object.fromEntries(categoriasAnteriores.map(({ categoria, centimos }) => [categoria, centimos]));
  const hayAnterior = categoriasAnteriores.length > 0;
  const filas = categorias.map(({ categoria, centimos }) => {
    const anterior = anteriorPorCategoria[categoria] || 0;
    const diferencia = centimos - anterior;
    const comparacion = hayAnterior
      ? `${capitalizar(nombreMesAnterior)}: ${formatearImporte(anterior)} (${formatearImporte(diferencia, { conSigno: true })})` : '';
    return `
      <li class="fila-categoria">
        <span class="fila-categoria-nombre">${escaparHTML(categoria)}</span>
        <span class="barra-categoria" aria-hidden="true"><span style="width: ${Math.round((centimos / maximo) * PORCENTAJE_COMPLETO)}%"></span></span>
        <span class="importe">${formatearImporte(centimos)}</span>
        ${comparacion ? `<span class="apagado fila-categoria-comparacion">${escaparHTML(comparacion)}</span>` : ''}
      </li>`;
  }).join('');
  const pie = hayAnterior ? `Comparado con ${nombreMesAnterior}.` : `${capitalizar(nombreMesAnterior)}: aún sin datos.`;
  return `
    <section class="tarjeta" aria-labelledby="titulo-categorias">
      <h2 id="titulo-categorias">Gasto por categoría</h2>
      <ul class="lista-categorias">${filas || '<li class="lista-vacia">Sin gastos este mes.</li>'}</ul>
      <p class="apagado">${escaparHTML(pie)}</p>
    </section>`;
}

// Recibe lo realizado del mes, el mes y hoy; devuelve «Movimientos del mes» con el formulario «Añadir movimiento».
function htmlMovimientosDelMes(realizados, mes, hoy) {
  const filas = realizados.map((movimiento) => {
    const esIngreso = movimiento.tipo === TIPO_INGRESO;
    return `
      <li class="fila-movimiento compacta">
        <div class="fila-movimiento-texto">
          <span class="fila-movimiento-concepto">${escaparHTML(movimiento.concepto)}</span>
          <span class="apagado">${escaparHTML(formatearFechaCorta(movimiento.fecha))} · ${escaparHTML(esIngreso ? 'Ingreso' : movimiento.categoria)}</span>
        </div>
        <span class="importe">${esIngreso ? '+' : '−'}${formatearImporte(movimiento.importeCentimos)}</span>
      </li>`;
  }).join('');
  return `
    <section class="tarjeta tarjeta-ancha" aria-labelledby="titulo-movimientos" data-plegable="movimientos-mes">
      <h2 id="titulo-movimientos">Movimientos del mes</h2>
      <p class="apagado">Lo que ya ha entrado o salido, de más reciente a más antiguo.</p>
      <ul class="lista-movimientos">${filas || '<li class="lista-vacia">Aún no ha entrado ni salido nada este mes.</li>'}</ul>
      <form class="formulario formulario-movimiento" id="form-movimiento" novalidate>
        <h3>Añadir movimiento</h3>
        ${htmlCamposMovimiento('movimiento', { tipo: TIPO_GASTO_VARIABLE, valores: { fecha: fechaPorDefectoEnMes(mes, hoy) } })}
        <button type="submit" class="boton boton-primario">Añadir movimiento</button>
      </form>
      <p class="apagado">Se puede añadir, editar o borrar un movimiento cuando quieras, no solo el día de revisión (${nombreDiaDeRevision('diaRevisionHogar')}).</p>
    </section>`;
}

// Recibe los datos, el mes y hoy; devuelve todo el balance del mes.
function htmlBloqueBalance(datos, mes, hoy) {
  const separados = separarMovimientosDelMes(datos, mes);
  const resumen = calcularResumenMes(separados);
  const mesAnterior = sumarMesesAMes(mes, -1);
  const mesSiguiente = sumarMesesAMes(mes, 1);
  const anteriores = separarMovimientosDelMes(datos, mesAnterior);
  const porFecha = (a, b) => fechaDeIngreso(a).localeCompare(fechaDeIngreso(b));
  return `
    <section class="tarjeta" aria-labelledby="titulo-balance">
      <h2 id="titulo-balance" tabindex="-1" data-clave-foco="titulo-balance">Balance del mes</h2>
      <div class="navegacion-semana">
        <button type="button" class="boton" data-accion="mes-balance-anterior" data-clave-foco="balance-mes-anterior" aria-label="Mes anterior: ${nombreDelMes(mesAnterior)}" aria-keyshortcuts="ArrowLeft" title="Mes anterior (flecha izquierda)">‹ ${capitalizar(nombreDelMes(mesAnterior))}</button>
        <span class="navegacion-semana-texto" aria-live="polite">${formatearMes(mes)}</span>
        <button type="button" class="boton" data-accion="mes-balance-siguiente" data-clave-foco="balance-mes-siguiente" aria-label="Mes siguiente: ${nombreDelMes(mesSiguiente)}" aria-keyshortcuts="ArrowRight" title="Mes siguiente (flecha derecha)">${capitalizar(nombreDelMes(mesSiguiente))} ›</button>
        ${mes === obtenerMesActual() ? '' : '<button type="button" class="boton" data-accion="mes-balance-actual">Este mes</button>'}
      </div>
      ${htmlCifrasBalance(resumen)}
    </section>
    <div class="rejilla">
      ${htmlTarjetaMovimientos({ titulo: 'Ingresos', coleccion: COLECCION_INGRESOS, movimientos: [...separados.ingresos].sort(porFecha), etiquetaTotal: 'Total de ingresos',
        texto: 'Se pueden cambiar cuantas veces haga falta. Los que esperas quedan pendientes hasta que los marques como cobrados.' })}
      ${htmlTarjetaMovimientos({ titulo: 'Gastos fijos', coleccion: COLECCION_GASTOS, movimientos: ordenarPorConcepto(separados.fijos), etiquetaTotal: 'Total fijos',
        texto: 'Siempre el mismo importe. Se repiten cada mes y los marcas cuando se pagan.' })}
      ${htmlTarjetaMovimientos({ titulo: 'Gastos variables', coleccion: COLECCION_GASTOS, etiquetaTotal: 'Total variables',
        movimientos: [...separados.variables].sort((a, b) => a.fecha.localeCompare(b.fecha)),
        texto: `El importe cambia cada mes. Los apuntas cuando llegan o el ${nombreDiaDeRevision('diaRevisionHogar')}.`, extra: htmlDisponibleVariables(resumen) })}
    </div>
    <div class="rejilla">
      ${htmlGastoPorCategoria(calcularGastoPorCategoria(separados.fijos, separados.variables),
        calcularGastoPorCategoria(anteriores.fijos, anteriores.variables), nombreDelMes(mesAnterior))}
      ${htmlMovimientosDelMes(listarMovimientosRealizados(separados), mes, hoy)}
    </div>`;
}

// Recibe una lista de movimientos y la devuelve ordenada por concepto.
function ordenarPorConcepto(movimientos) {
  return [...movimientos].sort((a, b) => a.concepto.localeCompare(b.concepto, 'es'));
}

// Recibe los datos y hoy; devuelve el resumen de Hogar para la página Hoy (balance y variables del mes).
function htmlResumenHogar(datos, hoy) {
  const mes = hoy.slice(0, 7);
  const separados = separarMovimientosDelMes(datos, mes);
  const sinDatos = separados.ingresos.length + separados.fijos.length + separados.variables.length === 0;
  const resumen = calcularResumenMes(separados);
  const variables = resumen.estadoDisponible === 'pasado'
    ? `${ICONO_AVISO}Variables: te has pasado en ${formatearImporte(resumen.totalVariables - resumen.disponible)}`
    : resumen.porcentajeGastado === null ? 'Variables: sin ingresos previstos' : `Variables: ${resumen.porcentajeGastado} % del disponible`;
  return `
    <section class="tarjeta" aria-labelledby="titulo-resumen-hogar">
      <h2 id="titulo-resumen-hogar">Hogar</h2>
      ${sinDatos ? '<p class="apagado">Aún no has apuntado movimientos este mes.</p>' : `
        <p class="apagado">Balance de ${nombreDelMes(mes)}</p>
        <p class="cifra-resumen">${formatearImporte(resumen.balance, { conSigno: true })}</p>
        <p class="${resumen.estadoDisponible === 'normal' ? 'apagado' : 'fecha-atencion'}">${variables}</p>`}
      <a class="volver" href="#hogar">Ir a Hogar</a>
    </section>`;
}

/* ----- Página Hogar: acciones del balance ----- */

// Recibe cuántos meses moverse (-1, +1) y cambia el mes del balance.
function moverMesBalance(meses) {
  estadoHogar.mesBalance = sumarMesesAMes(obtenerMesBalance(), meses);
  estadoHogar.movimientoEditando = null;
  claveFocoPendiente = meses < 0 ? 'balance-mes-anterior' : 'balance-mes-siguiente';  // el foco sigue en la flecha usada
  programarRepintado();
}
// Atajo ← / →: con el foco dentro de la tarjeta del balance cambia de mes
registrarAtajoPeriodo('[aria-labelledby="titulo-balance"]', () => moverMesBalance(-1), () => moverMesBalance(1));

// Vuelve el balance al mes de hoy.
function volverAlMesBalanceActual() {
  estadoHogar.mesBalance = null;
  programarRepintado();
}

// Recibe el formulario de movimientos y el mes; devuelve los datos tal como los necesita crearMovimiento.
function leerFormularioMovimiento(formulario, mes) {
  const campos = formulario.elements;
  const tipo = campos.tipo.value;
  const diaEscrito = campos.diaPrevisto ? campos.diaPrevisto.value.trim() : '';
  const casilla = (nombre) => Boolean(campos[nombre] && campos[nombre].checked);
  return {
    tipo,
    mes,
    concepto: campos.concepto.value,
    importeCentimos: leerImporte(campos.importe.value),
    categoria: campos.categoria.value,
    fecha: campos.fecha.value,
    diaPrevisto: tipo === TIPO_INGRESO && diaEscrito ? Number(diaEscrito) : null,
    marcado: tipo === TIPO_INGRESO ? casilla('cobrado') : casilla('pagado'),
    repetirCadaMes: casilla('repetirCadaMes'),
    aplicarSiguientes: casilla('aplicarSiguientes'),
    nota: campos.nota.value
  };
}

// Recibe el formulario «Añadir movimiento»: valida, guarda y lo deja listo para otro del mismo tipo.
async function enviarMovimiento(formulario) {
  const datos = leerFormularioMovimiento(formulario, obtenerMesBalance());
  const primerCampoErroneo = mostrarErroresFormulario(formulario, validarMovimiento(datos));
  if (primerCampoErroneo) {
    primerCampoErroneo.focus();
    return;
  }
  const movimiento = await crearMovimiento(datos);
  claveFocoPendiente = 'movimiento-concepto';
  mostrarNotificacion(`Apuntado: ${movimiento.concepto} (${formatearImporte(movimiento.importeCentimos)}).`);
}

// Recibe el botón «Editar» de un ingreso o gasto y abre su formulario.
function empezarEditarMovimiento(boton) {
  estadoHogar.movimientoEditando = boton.dataset.movimiento;
  const id = boton.dataset.movimiento.split('|')[1];
  claveFocoPendiente = `editar-${id}-concepto`;
  programarRepintado();
}

// Cierra el formulario de edición sin guardar.
function cancelarEditarMovimiento() {
  claveFocoPendiente = `editar-${estadoHogar.movimientoEditando}`;
  estadoHogar.movimientoEditando = null;
  programarRepintado();
}

// Recibe el formulario de edición de un movimiento: valida y guarda los cambios.
async function guardarEdicionMovimiento(formulario) {
  const [coleccion, id] = formulario.dataset.movimiento.split('|');
  const movimiento = await store.get(coleccion, id);
  const datos = leerFormularioMovimiento(formulario, movimiento.mes);
  const primerCampoErroneo = mostrarErroresFormulario(formulario, validarMovimiento({ ...movimiento, ...datos }));
  if (primerCampoErroneo) {
    primerCampoErroneo.focus();
    return;
  }
  claveFocoPendiente = `editar-${formulario.dataset.movimiento}`;
  estadoHogar.movimientoEditando = null;
  await editarMovimiento(coleccion, id, datos, { aplicarSiguientes: datos.aplicarSiguientes });
  mostrarNotificacion('Movimiento guardado.');
}

// Recibe el botón «Borrar» de un movimiento: pide confirmación (en un fijo que se repite,
// si solo este mes o también los siguientes) y lo borra.
async function confirmarBorrarMovimiento(boton) {
  const [coleccion, id] = boton.dataset.movimiento.split('|');
  const movimiento = await store.get(coleccion, id);
  if (!movimiento) return;
  let tambienSiguientes = false;
  if (movimiento.tipo === TIPO_GASTO_FIJO && movimiento.plantillaId) {
    const respuesta = await preguntarOpciones({
      titulo: 'Borrar gasto fijo',
      texto: `«${movimiento.concepto}» se repite cada mes. ¿Lo borro solo de este mes o también de los siguientes? Los meses pasados no se tocan.`,
      opciones: [
        { valor: 'solo-este', texto: 'Solo este mes' },
        { valor: 'siguientes', texto: 'Este mes y los siguientes', primario: true }
      ]
    });
    if (respuesta === null) return;
    tambienSiguientes = respuesta === 'siguientes';
  } else if (!(await pedirConfirmacion({ titulo: 'Borrar movimiento', texto: `Se borrará «${movimiento.concepto}».`, aceptar: 'Borrar' }))) {
    return;
  }
  estadoHogar.movimientoEditando = null;
  claveFocoPendiente = 'movimiento-concepto';
  await borrarMovimiento(coleccion, id, { tambienSiguientes });
  mostrarNotificacion(`Borrado: ${movimiento.concepto}.`);
}

// Recibe la casilla «Cobrado» o «Pagado» de un movimiento y lo marca o desmarca.
async function alMarcarMovimiento(casilla) {
  const [coleccion, id] = casilla.dataset.marcarMovimiento.split('|');
  await alternarMovimientoMarcado(coleccion, id);
}

registrarAcciones({
  'mes-balance-anterior': () => moverMesBalance(-1),
  'mes-balance-siguiente': () => moverMesBalance(1),
  'mes-balance-actual': () => volverAlMesBalanceActual(),
  'ir-al-balance': () => irASubpestana('hogar', 'balance', 'titulo-balance'),
  'ir-al-menu': () => irASubpestana('hogar', 'menu', 'titulo-menu'),
  'semana-sin-gastos': marcarSemanaSinGastos,
  'ir-a-movimiento': () => irASubpestana('hogar', 'balance', 'movimiento-concepto'),
  'editar-movimiento': empezarEditarMovimiento,
  'cancelar-editar-movimiento': () => cancelarEditarMovimiento(),
  'borrar-movimiento': confirmarBorrarMovimiento
});
registrarFormularios({
  'form-movimiento': enviarMovimiento,
  'editar-movimiento': guardarEdicionMovimiento
});
registrarCambio('input[data-marcar-movimiento]', alMarcarMovimiento);
