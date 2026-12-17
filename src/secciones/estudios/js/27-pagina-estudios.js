/* ----- Página Estudios ----- */

// Lo que el usuario está haciendo en Estudios (no se guarda)
const estadoEstudios = {
  asignatura: null,                    // id de la asignatura que filtra toda la página (null = todas)
  filtroTareas: FILTRO_ESTUDIOS_INICIAL,
  ordenHechas: null,                   // Orden de «Hechas»; se lee del dispositivo la primera vez (ordenDeHechas)
  editandoTarea: null,                 // id de la tarea que se está editando
  poniendoNota: null,                  // id de la tarea a la que se le está poniendo nota
  formularioAbierto: false,            // «Añadir a Estudios» está plegado tras «+ Añadir»
  editandoAlias: null,                 // id de la asignatura cuyos alias se están editando
  viendoOcultas: false,                // «Ver ocultas (N)» abierto en Descartadas
  semanaEntregas: null,                // Lunes de la semana elegida en «Entregas por semana» (null = ninguna; M-09)
  semanaCumplir: null                  // Lunes de la semana elegida en «Cumplir a tiempo» (null = ninguna; M-09)
};

// Recibe las asignaturas y la elegida; devuelve las <option> de un desplegable de asignatura.
function htmlOpcionesAsignatura(asignaturas, elegida) {
  return ['<option value="">Sin asignatura</option>'].concat(asignaturas.map((asignatura) =>
    `<option value="${escaparHTML(asignatura.id)}"${asignatura.id === elegida ? ' selected' : ''}>${escaparHTML(asignatura.nombre)}</option>`)).join('');
}

// Recibe el tipo elegido; devuelve las <option> del desplegable de tipo (Tarea, Entrega, Examen, Evento).
function htmlOpcionesTipo(elegido) {
  return TIPOS_TAREA.map((tipo) => `<option value="${tipo.id}"${tipo.id === elegido ? ' selected' : ''}>${tipo.nombre}</option>`).join('');
}

// Recibe el prefijo de los id, las asignaturas y los valores de la tarea (o {} si es nueva);
// devuelve los campos comunes de «Añadir a Estudios» y de editar: título, asignatura, tipo, fecha y evaluable.
function htmlCamposTareaEstudios(prefijo, asignaturas, valores) {
  const conFecha = valores.fecha !== undefined ? Boolean(valores.fecha) : true;
  return `
    <div class="campo">
      <label for="${prefijo}-titulo">Título</label>
      <input type="text" id="${prefijo}-titulo" name="titulo" value="${escaparHTML(valores.titulo || '')}" autocomplete="off"
        data-clave-foco="${prefijo}-titulo" aria-describedby="${prefijo}-error-titulo">
      <p class="error-campo" id="${prefijo}-error-titulo" data-error="titulo" hidden></p>
    </div>
    <div class="campos-en-linea">
      <div class="campo">
        <label for="${prefijo}-asignatura">Asignatura</label>
        <select id="${prefijo}-asignatura" name="asignatura">${htmlOpcionesAsignatura(asignaturas, valores.asignatura)}</select>
      </div>
      <div class="campo">
        <label for="${prefijo}-tipo">Tipo</label>
        <select id="${prefijo}-tipo" name="tipo" aria-describedby="${prefijo}-ayuda-tipo">${htmlOpcionesTipo(valores.tipo || TIPO_POR_DEFECTO)}</select>
      </div>
    </div>
    <p class="ayuda" id="${prefijo}-ayuda-tipo">Si eliges Examen, se te ofrece crear un plan de repaso.</p>
    <label class="casilla"><input type="checkbox" name="conFecha" ${conFecha ? 'checked' : ''}><span>Con fecha</span></label>
    <div class="campo" data-campo-fecha ${conFecha ? '' : 'hidden'}>
      <label for="${prefijo}-fecha">Fecha</label>
      <input type="date" id="${prefijo}-fecha" name="fecha" value="${escaparHTML(valores.fecha || obtenerHoy())}">
    </div>
    <label class="casilla"><input type="checkbox" name="evaluable" ${valores.evaluable ? 'checked' : ''}>
      <span>Evaluable (lleva nota)<span class="ayuda">Se podrá poner la nota en el registro.</span></span></label>`;
}

// Devuelve la clave de foco del principio de «Añadir a Estudios»: el título si está abierto o «+ Añadir» si está plegado.
function claveFocoAnadirEstudios() {
  return estadoEstudios.formularioAbierto ? 'estudios-titulo' : 'abrir-anadir-estudios';
}

// Recibe las asignaturas; devuelve «Añadir a Estudios» (categoría fija: Estudios), plegado tras «+ Añadir».
function htmlFormularioEstudios(asignaturas) {
  const abierto = estadoEstudios.formularioAbierto;
  const formulario = !abierto ? '' : `
      <form class="formulario" id="form-estudios" novalidate>
        ${htmlCamposTareaEstudios('estudios', asignaturas, { asignatura: estadoEstudios.asignatura })}
        <label class="casilla"><input type="checkbox" name="esDeClase">
          <span>Es de clase: apuntar en el Excel<span class="ayuda">Quedará «pendiente de apuntar» hasta que aparezca en la hoja.</span></span></label>
        <button type="submit" class="boton boton-primario">Añadir a Estudios</button>
      </form>`;
  return `
    <section class="tarjeta" aria-labelledby="titulo-anadir-estudios">
      <div class="tarjeta-cabecera"><h2 id="titulo-anadir-estudios">Añadir a Estudios</h2>
        <button type="button" class="boton" data-accion="abrir-anadir-estudios" data-clave-foco="abrir-anadir-estudios"
          aria-expanded="${abierto}" aria-controls="form-estudios">${abierto ? 'Cerrar' : '+ Añadir'}</button></div>
      ${formulario}
    </section>`;
}

// Recibe una asignatura; devuelve el formulario para editar sus alias (nombres en el Excel y en Canvas).
function htmlFormularioAlias(asignatura) {
  const id = escaparHTML(asignatura.id);
  const campo = (nombre, etiqueta, valores) => `
    <div class="campo">
      <label for="alias-${nombre}-${id}">${etiqueta}</label>
      <input type="text" id="alias-${nombre}-${id}" name="${nombre}" value="${escaparHTML((valores || []).join(', '))}" autocomplete="off"
        data-clave-foco="alias-${nombre}-${id}" aria-describedby="alias-ayuda-${id} alias-error-${id}">
    </div>`;
  return `
    <form class="formulario formulario-alias" data-formulario="alias" data-asignatura="${id}" novalidate>
      ${campo('aliasExcel', 'Nombres en el Excel', asignatura.aliasExcel)}
      ${campo('aliasCanvas', 'Nombres en Canvas', asignatura.aliasCanvas)}
      <p class="ayuda" id="alias-ayuda-${id}">Separados por comas. Con ellos se reconoce «${escaparHTML(asignatura.nombre)}» al leer el Excel o Canvas (además de su nombre).</p>
      <p class="error-campo" id="alias-error-${id}" data-error="alias" hidden></p>
      <div class="oferta-mover-alias" data-oferta-mover hidden></div>
      <div class="botones">
        <button type="submit" class="boton boton-primario">Guardar alias</button>
        <button type="button" class="boton" data-accion="cancelar-alias">Cancelar</button>
      </div>
    </form>`;
}

// Recibe una asignatura, su resumen y hoy; devuelve su tarjeta: un botón que filtra la página por ella
// y, debajo, «Editar alias» (que abre el formulario de alias en la propia tarjeta).
function htmlTarjetaAsignatura(asignatura, resumen, hoy) {
  let proxima = resumen.total === 0 ? 'Sin tareas todavía' : 'Al día · sin entregas pendientes';
  if (resumen.proxima) {
    const fecha = describirFechaTarea(resumen.proxima.fecha, hoy);
    proxima = `${fecha.texto} · ${resumen.proxima.titulo}`;
  }
  const elegida = estadoEstudios.asignatura === asignatura.id;
  const editandoAlias = estadoEstudios.editandoAlias === asignatura.id;
  return `
    <div class="caja-asignatura${editandoAlias ? ' editando' : ''}">
    <button type="button" class="tarjeta-asignatura" data-accion="filtrar-asignatura" data-asignatura="${escaparHTML(asignatura.id)}"
      data-clave-foco="tarjeta-asignatura-${escaparHTML(asignatura.id)}" aria-pressed="${elegida}"
      aria-label="Filtrar por ${escaparHTML(asignatura.nombreCompleto || asignatura.nombre)}: ${resumen.hechas} de ${resumen.total} hechas">
      <span class="tarjeta-asignatura-nombre">${escaparHTML(asignatura.nombre)}</span>
      <span class="barra-avance"><span style="width: ${resumen.porcentaje}%"></span></span>
      <span class="apagado">${resumen.hechas}/${resumen.total} hechas · ${resumen.pendientes} pendientes</span>
      <span>Media ${resumen.media === null ? '–' : formatearNota(resumen.media)}</span>
      <span class="apagado">${escaparHTML(proxima)}</span>
    </button>
    <button type="button" class="boton" data-accion="editar-alias" data-asignatura="${escaparHTML(asignatura.id)}"
      data-clave-foco="editar-alias-${escaparHTML(asignatura.id)}" aria-expanded="${editandoAlias}"
      aria-label="Editar los alias de ${escaparHTML(asignatura.nombre)}">Editar alias</button>
    ${editandoAlias ? htmlFormularioAlias(asignatura) : ''}
    </div>`;
}

// Recibe las asignaturas; devuelve los chips que filtran toda la página por asignatura («Todas» y una por asignatura).
function htmlChipsAsignatura(asignaturas) {
  const chip = (id, nombre) => `
    <button type="button" class="boton-filtro" data-accion="filtrar-asignatura" data-asignatura="${escaparHTML(id || '')}"
      data-clave-foco="chip-asignatura-${escaparHTML(id || 'todas')}" aria-pressed="${(estadoEstudios.asignatura || '') === (id || '')}">${escaparHTML(nombre)}</button>`;
  return `<div class="filtros" role="group" aria-label="Filtrar la página por asignatura">${chip(null, 'Todas')}${asignaturas.map((asignatura) => chip(asignatura.id, asignatura.nombre)).join('')}</div>`;
}

// Recibe las asignaturas, las tareas y notas de Estudios y hoy; devuelve el bloque «Asignaturas» (tarjetas con sus alias).
function htmlBloqueAsignaturas(asignaturas, estudios, notas, hoy) {
  const hechas = estudios.filter((tarea) => tarea.hecha).length;
  const porcentaje = estudios.length ? Math.round((hechas / estudios.length) * PORCENTAJE_COMPLETO) : 0;
  const tarjetas = asignaturas.map((asignatura) => {
    const deLaAsignatura = estudios.filter((tarea) => tarea.asignatura === asignatura.id);
    const susNotas = notas.filter((nota) => nota.asignaturaId === asignatura.id);
    return htmlTarjetaAsignatura(asignatura, resumirAsignatura(deLaAsignatura, susNotas, hoy), hoy);
  }).join('');
  return `
    <section class="tarjeta" aria-labelledby="titulo-asignaturas" data-plegable="asignaturas-estudios">
      <h2 id="titulo-asignaturas">Asignaturas</h2>
      <p class="apagado">${hechas} de ${estudios.length} tareas hechas · ${porcentaje} %. Pulsa una asignatura y la página se filtra por ella. En «Editar alias» van los nombres con que aparece en el Excel o en Canvas; para crear, renombrar o quitar asignaturas, <a href="#ajustes/estudios">Ajustes › Estudios</a>.</p>
      <div class="tarjetas-asignaturas">${tarjetas || '<p class="apagado">Aún no hay asignaturas. Créalas en <a href="#ajustes/estudios">Ajustes › Estudios</a>.</p>'}</div>
    </section>`;
}

// Recibe una tarea; devuelve su etiqueta de tipo cuando importa (examen con icono, entrega) o ''.
function htmlEtiquetaTipo(tarea) {
  if (tarea.tipo === TIPO_EXAMEN) return `<span class="fecha-atencion">${ICONO_AVISO}Examen</span>`;
  if (tarea.tipo === TIPO_ENTREGA) return '<span class="chip">Entrega</span>';
  return '';
}

// Recibe las asignaturas y una tarea; devuelve «Asignatura · Título» (o solo el título si no hay etiqueta de asignatura).
function conAsignatura(asignaturas, tarea) {
  return [etiquetaAsignatura(asignaturas, tarea), tarea.titulo].filter(Boolean).join(' · ');
}

// Recibe las tareas filtradas, las asignaturas y hoy; devuelve «Próximos N días» (N en Ajustes).
function htmlBloqueProximosEstudios(tareas, asignaturas, hoy) {
  const filas = calcularDiasEstudios(tareas, hoy).map(({ fecha, tareas: delDia }) => `
    <li class="dia-proximo${delDia.some((tarea) => tarea.tipo === TIPO_EXAMEN) ? ' con-examen' : ''}">
      <span class="dia-proximo-nombre">${escaparHTML(formatearFechaCorta(fecha))}${fecha === hoy ? ' · hoy' : ''}</span>
      ${delDia.length ? `<ul class="tareas-dia">${delDia.map((tarea) => `
        <li>${htmlEtiquetaTipo(tarea)} ${escaparHTML(conAsignatura(asignaturas, tarea))}</li>`).join('')}</ul>`
        : '<span class="apagado">Sin entregas</span>'}
    </li>`).join('');
  return `
    <section class="tarjeta" aria-labelledby="titulo-proximos-estudios">
      <h2 id="titulo-proximos-estudios">Próximos ${valorAjuste('diasProximosEstudios')} días</h2>
      <ol class="lista-dias">${filas}</ol>
    </section>`;
}

// Recibe un examen; devuelve su plan de repaso (temas con casilla, quitar y añadir) o el botón para crearlo.
function htmlPlanRepaso(examen) {
  const id = escaparHTML(examen.id);
  if (!examen.planRepaso) {
    return `<button type="button" class="boton" data-accion="crear-plan-repaso" data-tarea="${id}" data-clave-foco="crear-plan-${id}">Crear plan de repaso</button>`;
  }
  const hechos = examen.planRepaso.filter((tema) => tema.hecho).length;
  const temas = examen.planRepaso.map((tema) => `
    <li class="tema-repaso">
      <label class="casilla"><input type="checkbox" data-tema-marcar="${id}|${escaparHTML(tema.id)}" data-clave-foco="tema-${escaparHTML(tema.id)}" ${tema.hecho ? 'checked' : ''}>
        <span>${escaparHTML(tema.texto)}</span></label>
      <button type="button" class="boton boton-icono" data-accion="quitar-tema" data-tarea="${id}" data-tema="${escaparHTML(tema.id)}"
        aria-label="Quitar el tema «${escaparHTML(tema.texto)}»" title="Quitar">✕</button>
    </li>`).join('');
  return `
    <div class="plan-repaso">
      <p class="apagado">Plan de repaso · ${hechos} de ${examen.planRepaso.length} temas</p>
      <ul class="lista-temas">${temas}</ul>
      <form class="formulario-en-linea" data-formulario="tema-repaso" data-tarea="${id}" novalidate>
        <div class="campo">
          <label for="tema-${id}">Nuevo tema</label>
          <input type="text" id="tema-${id}" name="texto" autocomplete="off" data-clave-foco="nuevo-tema-${id}">
        </div>
        <button type="submit" class="boton">Añadir tema</button>
      </form>
    </div>`;
}

// Recibe las tareas filtradas, las asignaturas y hoy; devuelve «Exámenes de los próximos N días» (N en Ajustes).
function htmlBloqueExamenes(tareas, asignaturas, hoy) {
  const diasExamenes = valorAjuste('diasExamenes');
  const examenes = examenesProximos(tareas, hoy).map((examen) => {
    const dias = contarDiasEntre(hoy, examen.fecha);
    const cerca = estaCercaElExamen(examen, hoy);
    const cuenta = `${formatearFechaCorta(examen.fecha)} · ${describirCuentaAtras(dias)}`;
    return `
      <li class="examen">
        <span class="examen-titulo">${escaparHTML(conAsignatura(asignaturas, examen))}</span>
        <span class="${cerca ? 'fecha-atencion' : 'fecha-tarea'}">${cerca ? ICONO_AVISO : ''}${escaparHTML(cuenta)}</span>
        ${htmlPlanRepaso(examen)}
      </li>`;
  }).join('');
  return `
    <section class="tarjeta" aria-labelledby="titulo-examenes">
      <div class="tarjeta-cabecera"><h2 id="titulo-examenes">Exámenes de los próximos ${diasExamenes} días</h2><span class="etiqueta-etapa">A prueba</span></div>
      <p class="apagado">Naranja: faltan ${valorAjuste('diasExamenCerca')} días o menos. El plan de repaso es una lista de temas con casilla; lo probaremos en uso.</p>
      <ul class="lista-examenes">${examenes || `<li class="lista-vacia">Ningún examen en los próximos ${diasExamenes} días.</li>`}</ul>
    </section>`;
}

// Recibe una fila del registro ({ tarea, nota }) y las asignaturas; devuelve su línea con la nota o «Poner nota».
function htmlFilaNota({ tarea, nota }, asignaturas) {
  const id = escaparHTML(tarea.id);
  const detalle = [etiquetaAsignatura(asignaturas, tarea), tarea.fecha ? formatearFechaCorta(tarea.fecha) : ''].filter(Boolean).join(' · ');
  let valor = `<button type="button" class="boton" data-accion="poner-nota" data-tarea="${id}" data-clave-foco="poner-nota-${id}">${nota ? 'Cambiar' : 'Poner nota'}</button>`;
  if (estadoEstudios.poniendoNota === tarea.id) {
    valor = `
      <form class="formulario-en-linea" data-formulario="nota" data-tarea="${id}" novalidate>
        <div class="campo">
          <label for="nota-${id}">Nota (0 a 10)</label>
          <input type="text" id="nota-${id}" name="nota" inputmode="decimal" autocomplete="off" placeholder="7,5"
            value="${nota ? formatearNota(nota.notaDecimas) : ''}" data-clave-foco="nota-${id}" aria-describedby="nota-${id}-error">
        </div>
        <button type="submit" class="boton boton-primario">Guardar</button>
        ${nota ? `<button type="button" class="boton" data-accion="quitar-nota" data-tarea="${id}">Quitar nota</button>` : ''}
        <button type="button" class="boton" data-accion="cancelar-nota">Cancelar</button>
        <p class="error-campo" id="nota-${id}-error" data-error="nota" hidden></p>
      </form>`;
  }
  const textoNota = nota ? `
    <span class="nota-valor">${formatearNota(nota.notaDecimas)}</span>
    ${estaPorDebajoDelAprobado(nota.notaDecimas) ? `<span class="fecha-atencion">${ICONO_AVISO}por debajo de ${formatearNota(valorAjuste('notaAprobado'))}</span>` : ''}` : '';
  return `
    <li class="fila-nota">
      <div class="fila-movimiento-texto"><span>${escaparHTML(tarea.titulo)}</span><span class="apagado">${escaparHTML(detalle)}</span></div>
      ${textoNota}
      ${valor}
    </li>`;
}

// Recibe las notas y las asignaturas; devuelve las barras de media por asignatura (0 a 10, marca en el 5).
function htmlMediasPorAsignatura(notas, asignaturas) {
  const conNotas = asignaturas.filter((asignatura) => notas.some((nota) => nota.asignaturaId === asignatura.id));
  const sinNotas = asignaturas.filter((asignatura) => !conNotas.includes(asignatura)).map((asignatura) => asignatura.nombre);
  const barras = conNotas.map((asignatura) => {
    const media = calcularMedia(notas.filter((nota) => nota.asignaturaId === asignatura.id));
    return `
      <li class="fila-categoria">
        <span class="fila-categoria-nombre">${escaparHTML(asignatura.nombre)}</span>
        <span class="barra-categoria barra-media" aria-hidden="true"><span style="width: ${media}%"></span></span>
        <span class="importe">${formatearNota(media)}${estaPorDebajoDelAprobado(media) ? ` ${ICONO_AVISO}` : ''}</span>
      </li>`;
  }).join('');
  const aprobado = valorAjuste('notaAprobado');
  // La marca de la barra va en la nota de aprobado (las barras van de 0 a 10: las décimas son ya el porcentaje)
  return `
    <h3>Media por asignatura</h3>
    <p class="apagado">Escala de 0 a 10. La marca vertical indica el ${formatearNota(aprobado)} (nota de aprobado).</p>
    <ul class="lista-categorias" style="--marca-aprobado: ${aprobado}%">${barras || '<li class="lista-vacia">Sin notas todavía.</li>'}</ul>
    ${conNotas.length && sinNotas.length ? `<p class="apagado">Sin notas todavía: ${escaparHTML(sinNotas.join(', '))}.</p>` : ''}`;
}

// Recibe las tareas filtradas, las notas filtradas, las asignaturas y hoy; devuelve el «Registro de notas».
function htmlBloqueNotas(tareas, notas, asignaturas, hoy) {
  const filas = filasRegistroNotas(tareas, notas, hoy);
  const media = calcularMedia(notas);
  return `
    <section class="tarjeta" aria-labelledby="titulo-notas" data-plegable="registro-notas">
      <div class="tarjeta-cabecera"><h2 id="titulo-notas">Registro de notas</h2>
        <span>Media general ${media === null ? '–' : formatearNota(media)}</span></div>
      <p class="apagado">Solo aparecen las tareas marcadas como evaluables. Las que no llevan nota no entran aquí.</p>
      <ul class="lista-movimientos">${filas.map((fila) => htmlFilaNota(fila, asignaturas)).join('') || '<li class="lista-vacia">Aún no hay tareas evaluables para poner nota.</li>'}</ul>
      ${htmlMediasPorAsignatura(notas, asignaturas)}
    </section>`;
}

/* ----- Detalle de cada barra de «Cumplir a tiempo» y «Entregas por semana» (M-09) -----
   Las columnas y el detalle los pinta el núcleo (htmlColumnasDeGrafica y htmlDetalleDeGrafica, 13-paginas.js); aquí va
   qué semana está elegida y qué tareas cuenta. El estado de cada tarea va en texto, no solo en color. */
const TEXTO_ELIGE_SEMANA = 'Elige una semana de la gráfica para ver qué tareas cuenta.';

// Recibe los lunes de una gráfica y el elegido; devuelve su posición, o null si no hay ninguno o ya no está en la
// gráfica (al cambiar de semana o el ajuste de semanas).
function posicionDeSemanaElegida(lunes, elegido) {
  const posicion = lunes.indexOf(elegido);
  return posicion === -1 ? null : posicion;
}

// Recibe una tarea y las asignaturas; devuelve lo común de su línea en el detalle: asignatura, tipo, fecha límite y origen.
function htmlDatosEnDetalle(tarea, asignaturas) {
  const asignatura = etiquetaAsignatura(asignaturas, tarea);
  const tipo = nombreDeTipo(tarea.tipo || TIPO_POR_DEFECTO);
  return `${asignatura ? `<span class="chip">${escaparHTML(asignatura)}</span>` : ''}
    <span class="chip">${escaparHTML(tipo)}</span>
    <span>Fecha límite: ${escaparHTML(formatearFechaCorta(tarea.fecha))}</span>
    <span class="chip">${escaparHTML(describirOrigen(tarea))}</span>`;
}

// Recibe una tarea, las asignaturas, su estado en texto y su clase (verde si está hecha, naranja si requiere atención);
// devuelve su línea en el detalle de una barra.
function htmlFilaEnDetalle(tarea, asignaturas, estado, clase) {
  return `
    <li>
      <span class="fila-tarea-titulo">${escaparHTML(tarea.titulo)}</span>
      <span class="fila-tarea-detalles"><span class="${clase}">${escaparHTML(estado)}</span>${htmlDatosEnDetalle(tarea, asignaturas)}</span>
    </li>`;
}

// Recibe una tarea hecha; devuelve cuándo se hizo: «hecha el lun 10 nov» (en minúscula: va en mitad de la frase), o
// «sin fecha de hecha» si no la tiene, y si se marcó sola por su fecha (las del Excel y Canvas con fecha pasada), lo dice.
function describirCuandoSeHizo(tarea) {
  const cuando = tarea.fechaHecha ? `hecha el ${formatearFechaCorta(tarea.fechaHecha).toLowerCase()}` : 'sin fecha de hecha';
  return tarea.autoCompletada ? `${cuando} · hecha sola por su fecha` : cuando;
}

// Recibe una lista de tareas y una función que da su línea; devuelve la lista, o '' si está vacía.
function htmlListaEnDetalle(tareas, fila) {
  return tareas.length ? `<ul class="lista-detalle-grafica">${tareas.map(fila).join('')}</ul>` : '';
}

// Recibe las tareas filtradas, el lunes elegido, las asignaturas y hoy; devuelve el título y el contenido del detalle de
// una semana de «Entregas por semana».
function detalleDeEntregas(tareas, lunes, asignaturas, hoy) {
  const { hechas, pendientes, noEntranPorTipo } = detalleEntregasDeLaSemana(tareas, lunes);
  const filaHecha = (tarea) => htmlFilaEnDetalle(tarea, asignaturas, `Hecha · ${describirCuandoSeHizo(tarea)}`, 'hecho-texto');
  const filaPendiente = (tarea) => {
    if (estaPorConfirmar(tarea, hoy)) return htmlFilaEnDetalle(tarea, asignaturas, 'Pendiente · por confirmar', 'fecha-atencion');
    return estaVencidaSinPorConfirmar(tarea, hoy)
      ? htmlFilaEnDetalle(tarea, asignaturas, 'Pendiente · vencida', 'fecha-vencida')
      : htmlFilaEnDetalle(tarea, asignaturas, 'Pendiente', '');
  };
  const noEntran = Object.entries(noEntranPorTipo).map(([tipo, cuantas]) =>
    `${cuantas} de tipo ${nombreDeTipo(tipo)}`);
  const sinFecha = contarEntregasSinFecha(tareas);
  return {
    titulo: `Semana del ${etiquetaRangoSemana(lunes)}: ${contarConPalabra(hechas.length, 'hecha', 'hechas')}, ${contarConPalabra(pendientes.length, 'pendiente', 'pendientes')}`,
    contenido: `
      ${hechas.length + pendientes.length === 0 ? '<p class="apagado">Ninguna tarea, entrega ni examen con fecha esta semana.</p>' : ''}
      ${htmlListaEnDetalle([...hechas, ...pendientes], (tarea) => tarea.hecha ? filaHecha(tarea) : filaPendiente(tarea))}
      ${noEntran.length ? `<p class="apagado">No entran (solo cuentan tareas, entregas y exámenes): ${escaparHTML(noEntran.join(', '))} con fecha esta semana.</p>` : ''}
      ${sinFecha ? `<p class="apagado">${contarConPalabra(sinFecha, 'tarea, entrega o examen sin fecha', 'tareas, entregas o exámenes sin fecha')}: no salen en ninguna semana.</p>` : ''}`
  };
}

// Recibe las tareas filtradas, el lunes elegido, las asignaturas y hoy; devuelve el título y el contenido del detalle de
// una semana de «Cumplir a tiempo».
function detalleDeCumplir(tareas, lunes, asignaturas, hoy) {
  const { porcentaje, porEstado, sinFechaDeHecha, porConfirmar, noEvaluables } = detalleCumplirDeLaSemana(tareas, lunes, hoy);
  const cuentan = [
    ...porEstado['a-tiempo'].map((tarea) => htmlFilaEnDetalle(tarea, asignaturas, `A tiempo · ${describirCuandoSeHizo(tarea)}`, 'hecho-texto')),
    ...porEstado['con-retraso'].map((tarea) => htmlFilaEnDetalle(tarea, asignaturas, `Con retraso · ${describirCuandoSeHizo(tarea)}`, 'fecha-atencion')),
    ...porEstado.vencida.map((tarea) => htmlFilaEnDetalle(tarea, asignaturas, 'Vencida sin hacer', 'fecha-vencida'))
  ];
  const vencidas = porEstado.vencida.length;
  const resumen = `${porEstado['a-tiempo'].length} a tiempo · ${porEstado['con-retraso'].length} con retraso · ${vencidas} ${vencidas === 1 ? 'vencida' : 'vencidas'} sin hacer`;
  return {
    titulo: `Semana del ${etiquetaRangoSemana(lunes)}: ${porcentaje === null ? 'sin tareas que cuenten' : `${porcentaje} % a tiempo`}`,
    contenido: `
      <p>${cuentan.length ? resumen : 'Ninguna tarea evaluable con fecha esta semana que ya cuente.'}</p>
      ${cuentan.length ? `<ul class="lista-detalle-grafica">${cuentan.join('')}</ul>` : ''}
      ${porEstado['aun-no-cuenta'].length ? `<p class="apagado">Aún no cuentan (su fecha no ha llegado):</p>
        ${htmlListaEnDetalle(porEstado['aun-no-cuenta'], (tarea) => htmlFilaEnDetalle(tarea, asignaturas, 'Pendiente · aún no cuenta', ''))}` : ''}
      ${noEvaluables ? `<p class="apagado">No cuentan: ${contarConPalabra(noEvaluables, 'tarea no evaluable', 'tareas no evaluables')} con fecha esta semana.</p>` : ''}
      ${porConfirmar.length ? `<p class="apagado">No cuentan hasta que respondas en Hoy si la hiciste: ${contarConPalabra(porConfirmar.length, 'por confirmar', 'por confirmar')}.</p>
        ${htmlListaEnDetalle(porConfirmar, (tarea) => htmlFilaEnDetalle(tarea, asignaturas, 'Por confirmar', 'fecha-atencion'))}` : ''}
      ${sinFechaDeHecha.length ? `<p class="apagado">No cuentan: ${contarConPalabra(sinFechaDeHecha.length, 'hecha sin fecha de hecha', 'hechas sin fecha de hecha')}.</p>
        ${htmlListaEnDetalle(sinFechaDeHecha, (tarea) => htmlFilaEnDetalle(tarea, asignaturas, 'Hecha · sin fecha de hecha', 'hecho-texto'))}` : ''}`
  };
}

// Recibe la gráfica ('entregas' o 'cumplir'), los lunes, el elegido, los nombres de cada columna y el detalle elegido
// ({ titulo, contenido } o null); devuelve las opciones de las columnas y del detalle para el núcleo.
function opcionesDeDetalle(id, lunes, elegida, nombres, detalle, posicionInicial) {
  const comunes = { id, accion: `elegir-semana-${id}`, valores: lunes, elegida };
  return {
    columnas: { ...comunes, nombres, posicionInicial, nombreGrupo: id === 'entregas' ? 'Semanas de «Entregas por semana»' : 'Semanas de «Cumplir a tiempo»' },
    detalle: { ...comunes, ...(detalle || {}), textoVacio: TEXTO_ELIGE_SEMANA, textoAnterior: 'Semana anterior', textoSiguiente: 'Semana siguiente' }
  };
}

// Recibe las tareas filtradas, las asignaturas y hoy; devuelve «Cumplir a tiempo» y «Entregas por semana».
function htmlBloqueCumplir(tareas, asignaturas, hoy) {
  const cumplir = calcularCumplirDeLasSemanas(tareas, hoy);
  const semanas = calcularCumplirPorSemana(tareas, hoy);
  const entregas = calcularEntregasPorSemana(tareas, hoy);
  const filasCumplir = semanas.map((semana) => `<tr><th scope="row">Semana del ${escaparHTML(etiquetaSemana(semana.lunes))}</th>
    <td>${semana.porcentaje === null ? 'sin tareas que cuenten' : `${semana.porcentaje} %`}</td></tr>`).join('');
  const filasEntregas = entregas.map((semana) => `<tr><th scope="row">Semana del ${escaparHTML(etiquetaSemana(semana.lunes))}</th>
    <td>${semana.hechas} hechas, ${semana.pendientes} pendientes</td></tr>`).join('');
  const lunesCumplir = semanas.map((semana) => semana.lunes);
  const elegidaCumplir = posicionDeSemanaElegida(lunesCumplir, estadoEstudios.semanaCumplir);
  const detalleCumplir = opcionesDeDetalle('cumplir', lunesCumplir, elegidaCumplir,
    semanas.map((semana) => `Semana del ${etiquetaSemana(semana.lunes)}: ${semana.porcentaje === null ? 'sin tareas que cuenten' : `${semana.porcentaje} % a tiempo`}`),
    elegidaCumplir === null ? null : detalleDeCumplir(tareas, lunesCumplir[elegidaCumplir], asignaturas, hoy), lunesCumplir.length - 1);
  const lunesEntregas = entregas.map((semana) => semana.lunes);
  const elegidaEntregas = posicionDeSemanaElegida(lunesEntregas, estadoEstudios.semanaEntregas);
  const detalleEntregas = opcionesDeDetalle('entregas', lunesEntregas, elegidaEntregas,
    entregas.map((semana) => `Semana del ${etiquetaSemana(semana.lunes)}: ${contarConPalabra(semana.hechas, 'hecha', 'hechas')}, ${contarConPalabra(semana.pendientes, 'pendiente', 'pendientes')}`),
    elegidaEntregas === null ? null : detalleDeEntregas(tareas, lunesEntregas[elegidaEntregas], asignaturas, hoy), SEMANAS_ENTREGAS_ANTES);
  return `
    <section class="tarjeta" aria-labelledby="titulo-cumplir">
      <h2 id="titulo-cumplir">Cumplir a tiempo</h2>
      <p class="cifra-resumen">${cumplir.porcentaje === null ? '–' : `${cumplir.porcentaje} %`}</p>
      <p class="apagado">${cumplir.total ? `${cumplir.aTiempo} de ${cumplir.total} tareas evaluables con fecha, hechas a tiempo, en las últimas ${semanas.length} semanas.` : 'Aún no hay tareas evaluables con fecha que cuenten.'}</p>
      <p>${cumplir.aTiempo} a tiempo · ${cumplir.conRetraso} con retraso · ${cumplir.vencidas} ${cumplir.vencidas === 1 ? 'vencida' : 'vencidas'} sin hacer</p>
      ${htmlGraficaBarras(semanas.map((semana) => semana.porcentaje), semanas.map((semana) => etiquetaSemana(semana.lunes)), { posicionSuave: semanas.length - 1, detalle: detalleCumplir.columnas })}
      <div class="solo-lector"><table><caption>Porcentaje a tiempo por semana</caption><tbody>${filasCumplir}</tbody></table></div>
      <p class="apagado">A tiempo = hecha antes o el mismo día de su fecha. Solo cuentan las tareas evaluables de Estudios con fecha.</p>
      ${htmlDetalleDeGrafica(detalleCumplir.detalle)}
    </section>
    <section class="tarjeta" aria-labelledby="titulo-entregas-semana" data-plegable="entregas-semana">
      <h2 id="titulo-entregas-semana">Entregas por semana</h2>
      <p class="apagado">Tareas, entregas y exámenes: hechas (sólido) y pendientes (suave).</p>
      ${htmlGraficaApilada(entregas.map((semana) => semana.hechas), entregas.map((semana) => semana.pendientes), entregas.map((semana) => etiquetaSemana(semana.lunes)), { detalle: detalleEntregas.columnas })}
      <div class="solo-lector"><table><caption>Entregas por semana</caption><tbody>${filasEntregas}</tbody></table></div>
      ${htmlDetalleDeGrafica(detalleEntregas.detalle)}
    </section>`;
}

// Recibe una tarea de Estudios y las asignaturas; devuelve su formulario de edición.
function htmlEditarTareaEstudios(tarea, asignaturas) {
  return `
    <li class="fila-tarea">
      <form class="formulario editar-tarea" data-formulario="editar-tarea-estudios" data-tarea="${escaparHTML(tarea.id)}" novalidate>
        ${htmlCamposTareaEstudios(`editar-estudios-${tarea.id}`, asignaturas, tarea)}
        <div class="botones">
          <button type="submit" class="boton boton-primario">Guardar</button>
          <button type="button" class="boton" data-accion="cancelar-editar-tarea-estudios">Cancelar</button>
          ${htmlBotonBorrarODescartar(tarea)}
        </div>
      </form>
    </li>`;
}

// Recibe una tarea y dice si llegó de una fuente sin asignatura reconocida (se ofrece asignarla).
function estaSinAsignaturaDeFuente(tarea) {
  return !tarea.asignatura && (tarea.origen === FUENTE_EXCEL || tarea.origen === FUENTE_CANVAS);
}

// Recibe una tarea «sin asignatura» de una fuente y las asignaturas; devuelve el formulario para asignarla en un paso
// y, si se conoce el nombre que traía, guardarlo como alias. Si ese nombre no es de ninguna asignatura registrada,
// ofrece también crearla con ese nombre y asignarla (por ejemplo, «Filosofía» si no la tienes).
function htmlAsignarAsignatura(tarea, asignaturas) {
  const id = escaparHTML(tarea.id);
  const nombre = tarea.asignaturaEnFuente;
  const fuente = NOMBRE_FUENTE_CORTO[tarea.origen];
  const opciones = asignaturas.map((asignatura) => `<option value="${escaparHTML(asignatura.id)}">${escaparHTML(asignatura.nombre)}</option>`).join('');
  const nueva = nombre && !asignaturaDeFuente(nombre, tarea.origen, asignaturas) ? nombreParaAsignaturaNueva(nombre) : '';
  const crear = nueva ? `<button type="button" class="boton" data-accion="crear-asignatura-de-fuente" data-tarea="${id}"
        data-clave-foco="crear-asignatura-${id}">Crear la asignatura «${escaparHTML(nueva)}» y asignarla</button>` : '';
  return `
    <form class="formulario-en-linea asignar-asignatura" data-formulario="asignar-asignatura" data-tarea="${id}" novalidate>
      <div class="campo">
        <label for="asignar-${id}">Asignatura${nombre ? ` (en ${fuente}: «${escaparHTML(nombre)}»)` : ''}</label>
        <select id="asignar-${id}" name="asignatura" data-clave-foco="asignar-${id}" aria-describedby="asignar-${id}-error">
          <option value="">Elige una asignatura</option>${opciones}</select>
      </div>
      ${nombre ? `<label class="casilla"><input type="checkbox" name="guardarAlias" checked>
        <span>Guardar «${escaparHTML(nombre)}» como nombre en ${fuente}<span class="ayuda">Se asignan también las demás con ese nombre y las próximas lecturas.</span></span></label>` : ''}
      <div class="botones"><button type="submit" class="boton boton-primario">Asignar</button>${crear}</div>
      <p class="error-campo" id="asignar-${id}-error" data-error="asignatura" hidden></p>
    </form>`;
}

// Recibe una tarea de Estudios, las asignaturas y hoy; devuelve su fila de la lista con origen y si es evaluable.
function htmlFilaTareaEstudios(tarea, asignaturas, hoy) {
  if (estadoEstudios.editandoTarea === tarea.id) return htmlEditarTareaEstudios(tarea, asignaturas);
  const id = escaparHTML(tarea.id);
  let fecha;
  if (tarea.hecha) {
    const estado = estadoCumplimiento(tarea, hoy);
    const cuando = tarea.fechaHecha ? ` · ${escaparHTML(formatearFechaCorta(tarea.fechaHecha))}` : '';
    fecha = `<span class="hecho-texto">${ICONO_HECHO}Hecha${cuando}${estado === 'a-tiempo' ? ' · a tiempo' : estado === 'con-retraso' ? ' · con retraso' : ''}</span>`;
  } else {
    const descrita = describirFechaTarea(tarea.fecha, hoy);
    // Por confirmar no se llama «vencida»: aún no se sabe si la hiciste (lo dice su chip)
    fecha = estaPorConfirmar(tarea, hoy) ? `<span class="fecha-tarea">${escaparHTML(formatearFechaCorta(tarea.fecha))}</span>`
      : descrita.vencida ? `<span class="fecha-vencida">${ICONO_AVISO}${escaparHTML(descrita.texto)}</span>`
      : `<span class="${tarea.fecha ? 'fecha-tarea' : ''}">${escaparHTML(descrita.texto)}</span>`;
  }
  // Las hechas se pueden desmarcar desde aquí (salvo las copias de una tarea repetida, que son historial)
  const casilla = tarea.hecha
    ? `<input type="checkbox" data-estudios-desmarcar="${id}" checked ${tarea.serieId ? 'disabled' : ''}>`
    : `<input type="checkbox" data-tarea-id="${id}">`;
  const sinAsignatura = estaSinAsignaturaDeFuente(tarea);
  const etiqueta = etiquetaAsignatura(asignaturas, tarea);
  return `
    <li class="fila-tarea con-acciones${sinAsignatura ? ' con-asignar' : ''}">
      <label class="casilla">
        ${casilla}
        <span>
          <span class="fila-tarea-titulo">${escaparHTML(tarea.titulo)}</span>
          <span class="fila-tarea-detalles">
            ${fecha}
            ${etiqueta ? `<span class="chip">${escaparHTML(etiqueta)}</span>` : ''}
            ${sinAsignatura ? `<span class="fecha-atencion">${ICONO_AVISO}Sin asignatura</span>` : ''}
            ${estaPorConfirmar(tarea, hoy) ? `<span class="fecha-atencion">${ICONO_AVISO}Por confirmar</span>` : ''}
            <span class="chip">${escaparHTML(describirOrigen(tarea))}</span>
            ${htmlParejaEnCanvas(tarea)}
            ${htmlDetallesPractica(tarea)}
            <span>${tarea.evaluable ? 'Evaluable' : 'No evaluable'}</span>
          </span>
        </span>
      </label>
      <div class="acciones-fila">
        <button type="button" class="boton" data-accion="editar-tarea-estudios" data-tarea="${id}"
          data-clave-foco="editar-estudios-${id}" aria-label="Editar «${escaparHTML(tarea.titulo)}»">Editar</button>
        ${htmlBotonBorrarODescartar(tarea)}
        ${htmlBotonSepararDeCanvas(tarea)}
      </div>
      ${sinAsignatura ? htmlAsignarAsignatura(tarea, asignaturas) : ''}
    </li>`;
}

// Recibe una tarea descartada, las asignaturas y si está oculta; devuelve su fila. En «Descartadas»: «Recuperar» y
// «Quitar de la lista»; en las ocultas: «Recuperar» y «Volver a Descartadas».
function htmlFilaDescartada(tarea, asignaturas, oculta) {
  const id = escaparHTML(tarea.id);
  const titulo = escaparHTML(tarea.titulo);
  const detalles = [etiquetaAsignatura(asignaturas, tarea), describirOrigen(tarea),
    tarea.descartadaEl ? `descartada el ${formatearFechaCorta(tarea.descartadaEl)}` : ''].filter(Boolean).join(' · ');
  const segundo = oculta
    ? `<button type="button" class="boton" data-accion="devolver-a-descartadas" data-tarea="${id}" aria-label="Volver a Descartadas «${titulo}»">Volver a Descartadas</button>`
    : `<button type="button" class="boton" data-accion="quitar-descartada" data-tarea="${id}" aria-label="Quitar de la lista «${titulo}» (sigue sin volver a crearse)">Quitar de la lista</button>`;
  return `
      <li class="fila-tarea con-acciones">
        <span class="fila-descartada"><span class="fila-tarea-titulo">${titulo}</span>
          <span class="fila-tarea-detalles">${escaparHTML(detalles)}</span></span>
        <div class="acciones-fila">
          <button type="button" class="boton" data-accion="recuperar-tarea" data-tarea="${id}" data-clave-foco="recuperar-${id}"
            aria-label="Recuperar «${titulo}»">Recuperar</button>
          ${segundo}
        </div>
      </li>`;
}

// Recibe las tareas descartadas (ya filtradas por asignatura) y las asignaturas; devuelve la tarjeta «Descartadas (N)»
// (plegada por defecto, ver 37-tarjetas-plegables.js) con sus filas, «Quitar todas de la lista» y, si hay ocultas,
// «Ver ocultas (N)» con las suyas; o '' si no hay ninguna descartada.
function htmlTareasDescartadas(descartadas, asignaturas) {
  if (descartadas.length === 0) return '';
  const enLista = descartadas.filter((tarea) => !tarea.ocultaEnDescartadas);
  const ocultas = descartadas.filter((tarea) => tarea.ocultaEnDescartadas);
  const verOcultas = ocultas.length === 0 ? '' : `
      <button type="button" class="boton boton-enlace" data-accion="ver-ocultas" data-clave-foco="ver-ocultas"
        aria-expanded="${estadoEstudios.viendoOcultas}" aria-controls="lista-ocultas">${estadoEstudios.viendoOcultas ? 'Ocultar las ocultas' : `Ver ocultas (${ocultas.length})`}</button>
      ${estadoEstudios.viendoOcultas ? `<ul class="lista-tareas" id="lista-ocultas" data-lista="tareas-ocultas" aria-label="Descartadas ocultas">
        ${ocultas.map((tarea) => htmlFilaDescartada(tarea, asignaturas, true)).join('')}</ul>` : ''}`;
  // «Quitar todas» actúa sobre las filas que se ven (con el filtro de asignatura, solo las de esa asignatura)
  const quitarTodas = enLista.length === 0 ? '' : `
      <div class="botones">
        <button type="button" class="boton" data-accion="quitar-todas-descartadas" data-clave-foco="quitar-todas-descartadas"
          aria-describedby="ayuda-descartadas">Quitar todas de la lista</button>
      </div>`;
  return `
    <section class="tarjeta tareas-descartadas" aria-labelledby="titulo-descartadas" data-plegable="descartadas">
      <h2 id="titulo-descartadas">Descartadas (${enLista.length})</h2>
      <p class="apagado" id="ayuda-descartadas">Del Excel o de Canvas, ocultas: no salen en las listas, el calendario, el foco ni las estadísticas, y las lecturas no las vuelven a crear. «Quitar de la lista» la saca de aquí sin que vuelva a crearse (no se pueden borrar: la siguiente lectura las volvería a crear).</p>
      <ul class="lista-tareas" data-lista="tareas-descartadas" aria-labelledby="titulo-descartadas">${enLista.map((tarea) => htmlFilaDescartada(tarea, asignaturas, false)).join('')}</ul>
      ${quitarTodas}
      ${verOcultas}
    </section>`;
}

// Recibe las tareas filtradas, las asignaturas y hoy; devuelve la lista «Tareas» con los chips de asignatura, sus
// filtros y la leyenda de orígenes. Las descartadas van en su propia tarjeta, justo debajo (htmlTareasDescartadas).
function htmlBloqueTareasEstudios(tareas, asignaturas, hoy) {
  const visibles = filtrarTareasEstudios(tareas, estadoEstudios.filtroTareas, hoy);
  const filtros = FILTROS_TAREAS_ESTUDIOS.map((filtro) => `
    <button type="button" class="boton-filtro" data-accion="filtrar-tareas-estudios" data-filtro="${filtro.id}"
      data-clave-foco="filtro-estudios-${filtro.id}" aria-pressed="${estadoEstudios.filtroTareas === filtro.id}">${filtro.nombre}</button>`).join('');
  return `
    <section class="tarjeta" aria-labelledby="titulo-tareas-estudios" data-plegable="tareas-estudios">
      <div class="tarjeta-cabecera"><h2 id="titulo-tareas-estudios">Tareas</h2><span class="apagado">${visibles.length}</span></div>
      ${htmlChipsAsignatura(asignaturas)}
      <div class="filtros" role="group" aria-label="Filtrar tareas">${filtros}</div>
      <ul class="lista-tareas" data-lista="tareas-estudios">${visibles.map((tarea) => htmlFilaTareaEstudios(tarea, asignaturas, hoy)).join('') || '<li class="lista-vacia">No hay tareas con este filtro.</li>'}</ul>
      <p class="apagado">«Excel»: está en la hoja Agenda. «Canvas»: viene de Canvas. «Mía»: solo existe en tu panel. «Pendiente de apuntar»: de clase, aún no está en el Excel. «Ya no está en el Excel»: la fila desapareció; tú decides si se queda. «Prácticas del Excel»: de tu fila de prácticas; «Corregida» y su progreso salen del Excel. «Evaluable»: lleva nota y pasa al registro. «Sin asignatura»: el nombre no se reconoció; asígnala y guárdalo como alias. «Borrar»: solo en las tuyas, con «Deshacer». «Descartar»: las del Excel o Canvas no se borran (la siguiente lectura las volvería a crear); se ocultan y se recuperan en «Descartadas».</p>
    </section>`;
}

// Devuelve el orden de «Hechas» ('asignatura' | 'fecha'): el guardado en este dispositivo o el inicial.
function ordenDeHechas() {
  if (!estadoEstudios.ordenHechas) {
    const guardado = leerPreferenciaDeDispositivo(PREFERENCIA_ORDEN_HECHAS);
    estadoEstudios.ordenHechas = ORDENES_HECHAS.some((orden) => orden.id === guardado) ? guardado : ORDEN_HECHAS_INICIAL;
  }
  return estadoEstudios.ordenHechas;
}

// Recibe las tareas (ya filtradas por asignatura), las asignaturas y hoy; devuelve la tarjeta «Hechas (N)», plegada
// por defecto, con el selector «Por asignatura / Por fecha». Cada lista lleva data-lista="hechas-estudios".
function htmlBloqueHechasEstudios(tareas, asignaturas, hoy) {
  const orden = ordenDeHechas();
  const total = tareas.filter((tarea) => tarea.hecha).length;
  const opciones = ORDENES_HECHAS.map((opcion) => `
    <button type="button" class="boton-filtro" data-accion="ordenar-hechas" data-orden="${opcion.id}"
      data-clave-foco="orden-hechas-${opcion.id}" aria-pressed="${orden === opcion.id}">${opcion.nombre}</button>`).join('');
  const lista = (nombre, hechas) => `
    <ul class="lista-tareas" data-lista="hechas-estudios" aria-label="${escaparHTML(nombre)}">${hechas.map((tarea) => htmlFilaTareaEstudios(tarea, asignaturas, hoy)).join('')}</ul>`;
  let cuerpo;
  if (total === 0) cuerpo = '<ul class="lista-tareas" data-lista="hechas-estudios" aria-label="Hechas"><li class="lista-vacia">Aún no hay tareas hechas.</li></ul>';
  else if (orden === 'fecha') cuerpo = lista('Hechas, la más reciente primero', ordenarHechasPorFecha(tareas));
  else cuerpo = agruparHechasPorAsignatura(tareas, asignaturas).map((grupo) => `
    <h3 class="titulo-grupo-hechas">${escaparHTML(grupo.nombre)} <span class="apagado">${grupo.tareas.length}</span></h3>${lista(grupo.nombre, grupo.tareas)}`).join('');
  return `
    <section class="tarjeta" aria-labelledby="titulo-hechas-estudios" data-plegable="hechas-estudios">
      <div class="tarjeta-cabecera"><h2 id="titulo-hechas-estudios">Hechas</h2><span class="apagado">${total}</span></div>
      <div class="filtros" role="group" aria-label="Ordenar las hechas">${opciones}</div>
      ${cuerpo}
    </section>`;
}

// Recibe los datos y hoy; devuelve cuántas cosas piden atención en «Esta semana»: exámenes cerca y pendientes de apuntar o actualizar.
function contarAvisosDeEstaSemana(datos, hoy) {
  const tareas = tareasDeEstudios(datos.tasks);
  return examenesProximos(tareas, hoy).filter((examen) => estaCercaElExamen(examen, hoy)).length
    + listarPendientesDeApuntar(tareas, datos.asignaturas).length + listarDiferenciasConElExcel(tareas).length;
}

// Partes de Estudios (ver 36-subpestanas.js). Estudios no tiene vista de detalle.
const SUBPESTANAS_ESTUDIOS = [
  // Avisos: exámenes cerca y pendientes de apuntar (Esta semana), vencidas y por confirmar (Tareas), archivos por revisar y
  // parejas «¿Es la misma tarea?» (Fuentes): lo que ya señalan esos bloques
  { id: 'semana', titulo: 'Esta semana', avisos: (datos, hoy) => contarAvisosDeEstaSemana(datos, hoy) },
  { id: 'tareas', titulo: 'Tareas', avisos: (datos, hoy) => tareasDeEstudios(datos.tasks).filter((tarea) => estaVencidaSinPorConfirmar(tarea, hoy) || estaPorConfirmar(tarea, hoy)).length },
  { id: 'asignaturas', titulo: 'Asignaturas y notas' },
  { id: 'progreso', titulo: 'Progreso' },
  { id: 'fuentes', titulo: 'Fuentes', avisos: (datos) => pendientesCarpetasPorRevisar(datos.pendientesCarpetas || []).length + listarParejasMismaTarea(tareasDeEstudios(datos.tasks)).length }
];

// Recibe los datos, el id de la ruta (no se usa: Estudios no tiene detalle) y la subpestaña abierta; devuelve la página
// Estudios. Si hay una asignatura elegida, todos los bloques se filtran por ella.
async function vistaEstudios(datos, id, subpestana) {
  const hoy = obtenerHoy();
  const asignaturas = datos.asignaturas;
  const estudios = tareasDeEstudios(datos.tasks);
  const tareas = filtrarPorAsignatura(estudios, estadoEstudios.asignatura);
  const notas = estadoEstudios.asignatura ? datos.notas.filter((nota) => nota.asignaturaId === estadoEstudios.asignatura) : datos.notas;
  const nombreFiltro = nombreAsignatura(asignaturas, estadoEstudios.asignatura);
  const ajustes = documentoDeAjustes(datos.ajustes);
  // «Pendientes de apuntar» solo sale cuando hay algo: si no, no queda un hueco vacío
  const pendientesDeApuntar = htmlPendientesDeApuntar(tareas, asignaturas, ajustes);
  const filtro = estadoEstudios.asignatura ? `
    <p class="aviso-filtro">Solo <strong>${escaparHTML(nombreFiltro)}</strong>
      <button type="button" class="boton" data-accion="quitar-filtro-asignatura" data-clave-foco="quitar-filtro-asignatura">Quitar filtro</button></p>` : '';
  // Reparto de DECISIONES.md · Estudios; la línea de estado y el filtro van siempre arriba
  const bloquesPorSubpestana = {
    semana: () => (pendientesDeApuntar ? `<div class="rejilla">${pendientesDeApuntar}</div>` : '')
      + `<div class="rejilla">${htmlBloqueProximosEstudios(tareas, asignaturas, hoy)}${htmlBloqueExamenes(tareas, asignaturas, hoy)}</div>`,
    tareas: () => htmlBloqueTareasEstudios(tareas, asignaturas, hoy)
      + htmlBloqueHechasEstudios(tareas, asignaturas, hoy)
      + htmlTareasDescartadas(filtrarPorAsignatura(datos.tareasDescartadas, estadoEstudios.asignatura), asignaturas)
      + htmlFormularioEstudios(asignaturas),
    asignaturas: () => htmlBloqueAsignaturas(asignaturas, estudios, datos.notas, hoy) + htmlBloqueNotas(tareas, notas, asignaturas, hoy),
    progreso: () => `<div class="rejilla">${htmlBloqueCumplir(tareas, asignaturas, hoy)}</div>`,
    fuentes: () => {
      const mismaTarea = htmlMismaTarea(tareas, asignaturas);   // Solo sale cuando hay parejas por revisar
      return htmlEstadoFuentes(ajustes, [...datos.tasks, ...datos.tareasDescartadas, ...datos.tareasUnidas], asignaturas)
        + (mismaTarea ? `<div class="rejilla">${mismaTarea}</div>` : '')
        + htmlCambiosFuentes(datos.cambiosFuentes, datos.tasks, asignaturas)
        + htmlTarjetasCarpetas(datos.novedadesCarpetas, ajustes, datos.pendientesCarpetas || [], datos.snapshotCarpetas || []);   // «Por revisar» y «Novedades» (39c)
    }
  };
  return {
    cabecera: '<h1>Estudios</h1><div class="subtitulo">Excel de clase y Canvas: solo lectura</div>',
    cuerpo: htmlLineaEstadoFuentes(ajustes) + filtro + bloquesPorSubpestana[subpestana]()
  };
}

// Recibe los datos y hoy; devuelve el resumen de Estudios para Hoy: el próximo examen y «Cumplir a tiempo».
function htmlResumenEstudios(datos, hoy) {
  const estudios = tareasDeEstudios(datos.tasks);
  const examen = examenesProximos(estudios, hoy)[0];
  const cumplir = calcularCumplirDeLasSemanas(estudios, hoy);
  return `
    <section class="tarjeta" aria-labelledby="titulo-resumen-estudios">
      <h2 id="titulo-resumen-estudios">Estudios</h2>
      <p class="apagado">Próximo examen</p>
      <p class="cifra-resumen-texto">${examen
        ? escaparHTML(`${formatearFechaCorta(examen.fecha)} · ${etiquetaAsignatura(datos.asignaturas, examen) || examen.titulo}`)
        : `Ninguno en los próximos ${valorAjuste('diasExamenes')} días`}</p>
      <p class="apagado">Cumplir a tiempo: ${cumplir.porcentaje === null ? 'aún sin datos' : `${cumplir.porcentaje} %`}</p>
      <a class="volver" href="#estudios">Ir a Estudios</a>
    </section>`;
}

/* ----- Página Estudios: acciones ----- */

// Recibe el botón de una asignatura (chip o tarjeta) y filtra la página por ella (pulsar la misma la quita).
function elegirAsignatura(boton) {
  const asignatura = boton.dataset.asignatura || null;
  estadoEstudios.asignatura = estadoEstudios.asignatura === asignatura ? null : asignatura;
  claveFocoPendiente = boton.dataset.claveFoco;
  programarRepintado();
}

// Quita el filtro por asignatura.
function quitarFiltroAsignatura() {
  estadoEstudios.asignatura = null;
  // El chip «Todas» solo vive en «Asignaturas y notas»; en otra parte el foco va a la pestaña activa (siempre existe)
  const activa = subpestanaActivaDeLaPagina('estudios', leerRuta().id);
  claveFocoPendiente = activa === 'asignaturas' ? 'chip-asignatura-todas' : `subpestana-${activa}`;
  programarRepintado();
}

// Abre o pliega «Añadir a Estudios». Al abrir, el foco va al título.
function alternarAnadirEstudios() {
  estadoEstudios.formularioAbierto = !estadoEstudios.formularioAbierto;
  claveFocoPendiente = estadoEstudios.formularioAbierto ? 'estudios-titulo' : 'abrir-anadir-estudios';
  programarRepintado();
}

// Recibe el botón «Editar alias» de una asignatura y abre (o cierra) su formulario.
function empezarEditarAlias(boton) {
  const asignatura = boton.dataset.asignatura;
  estadoEstudios.editandoAlias = estadoEstudios.editandoAlias === asignatura ? null : asignatura;
  claveFocoPendiente = estadoEstudios.editandoAlias ? `alias-aliasExcel-${asignatura}` : boton.dataset.claveFoco;
  programarRepintado();
}

// Cierra el formulario de alias sin guardar.
function cancelarAlias() {
  claveFocoPendiente = `editar-alias-${estadoEstudios.editandoAlias}`;
  estadoEstudios.editandoAlias = null;
  programarRepintado();
}

// Recibe el formulario, el campo y el mensaje de error (o null); enseña el error del formulario y lleva allí el foco, o lo quita.
function mostrarErrorEnLinea(formulario, campo, mensaje) {
  const error = buscar('.error-campo', formulario);
  error.hidden = !mensaje;
  error.textContent = mensaje || '';
  campo.setAttribute('aria-invalid', String(Boolean(mensaje)));
  if (mensaje) campo.focus();
}

// Recibe el choque que devuelve la lógica ({ alias, otra }); devuelve el texto del error para el usuario.
function describirChoqueDeAlias(choque) {
  return `«${choque.alias}» ya es un nombre de ${choque.otra.nombre}. Un alias no puede servir para dos asignaturas.`;
}

// Recibe el formulario de alias y los guarda si no chocan con los de otra asignatura.
async function enviarAlias(formulario) {
  const asignaturaId = formulario.dataset.asignatura;
  const alias = { aliasExcel: separarPorComas(formulario.elements.aliasExcel.value), aliasCanvas: separarPorComas(formulario.elements.aliasCanvas.value) };
  const resultado = await guardarAliasAsignatura(asignaturaId, alias);
  mostrarOfertaMoverAlias(formulario, '');
  // Un nombre en uso o que ya es de otra asignatura: el aviso ofrece «Moverlo de A a B» (44-mover-alias.js)
  if (resultado.enUso) {
    mostrarErrorEnLinea(formulario, formulario.elements.aliasExcel, await ofrecerMoverDesdeEnUso(formulario, resultado.enUso, asignaturaId));
    return;
  }
  if (!resultado.ok) {
    if (resultado.choque) {
      const mover = await ofrecerMoverDesdeChoque(formulario, resultado.choque, asignaturaId);
      mostrarErrorEnLinea(formulario, formulario.elements.aliasExcel, `${describirChoqueDeAlias(resultado.choque)}${mover}`);
    }
    return;
  }
  estadoEstudios.editandoAlias = null;
  claveFocoPendiente = `editar-alias-${asignaturaId}`;
  programarRepintado();
  mostrarNotificacion(`Alias guardados${resultado.asignadas ? `; ${resultado.asignadas === 1 ? 'asignada 1 tarea que estaba' : `asignadas ${resultado.asignadas} tareas que estaban`} sin asignatura` : ''}.`);
}

// Recibe el elemento desde el que se asignó (formulario o botón) y el id de la tarea; devuelve a dónde va el foco: a la
// fila de la tarea en la lista o, si se asignó desde Estado de las fuentes › Canvas, a «Leer Canvas ahora» (la lista de
// sin asignatura se cierra: la tarea ya no está en ella).
function claveFocoTrasAsignar(elemento, tareaId) {
  if (!elemento.closest('#canvas-sin-asignatura')) return `editar-estudios-${tareaId}`;
  estadoFuentes.asignandoDeCanvas = null;
  return 'leer-canvas';
}

// Recibe el formulario «Asignar» de una tarea sin asignatura: la asigna y, si se marcó, guarda el nombre como alias.
async function enviarAsignarAsignatura(formulario) {
  const campos = formulario.elements;
  if (!campos.asignatura.value) {
    mostrarErrorEnLinea(formulario, campos.asignatura, 'Elige la asignatura.');
    return;
  }
  const guardarAlias = Boolean(campos.guardarAlias && campos.guardarAlias.checked);
  const resultado = await asignarAsignaturaDeFuente(formulario.dataset.tarea, campos.asignatura.value, guardarAlias);
  if (!resultado.ok) {
    if (resultado.choque) mostrarErrorEnLinea(formulario, campos.asignatura, describirChoqueDeAlias(resultado.choque));
    return;
  }
  claveFocoPendiente = claveFocoTrasAsignar(formulario, formulario.dataset.tarea);
  programarRepintado();  // El repintado del guardado pudo llegar antes de saber a dónde va el foco
  const cuantas = resultado.asignadas === 1 ? '1 tarea' : `${resultado.asignadas} tareas`;
  mostrarNotificacion(guardarAlias ? `Asignatura asignada a ${cuantas}; el nombre queda guardado como alias.` : 'Asignatura asignada.');
}

// Recibe el botón «Crear la asignatura «…» y asignarla»; la crea con el nombre que traía la tarea y la asigna.
async function crearAsignaturaDesdeBoton(boton) {
  const resultado = await crearAsignaturaDeFuente(boton.dataset.tarea);
  if (!resultado.ok) {
    mostrarNotificacion(resultado.choque ? describirChoqueDeAlias(resultado.choque) : 'No se ha podido crear la asignatura.');
    return;
  }
  claveFocoPendiente = claveFocoTrasAsignar(boton, boton.dataset.tarea);
  programarRepintado();  // El repintado del guardado pudo llegar antes de saber a dónde va el foco
  const cuantas = resultado.asignadas === 1 ? '1 tarea' : `${resultado.asignadas} tareas`;
  mostrarNotificacion(`Asignatura «${resultado.asignatura.nombre}» creada y asignada a ${cuantas}. Las próximas lecturas la reconocen.`);
}

// Recibe el formulario de Estudios (alta o edición) y devuelve los datos de la tarea.
function leerFormularioEstudios(formulario) {
  const campos = formulario.elements;
  return {
    titulo: campos.titulo.value,
    categoria: CATEGORIA_ESTUDIOS,
    asignatura: campos.asignatura.value || null,
    tipo: campos.tipo.value,
    fecha: campos.conFecha.checked ? campos.fecha.value : null,
    evaluable: campos.evaluable.checked,
    esDeClase: Boolean(campos.esDeClase && campos.esDeClase.checked)
  };
}

// Recibe el formulario «Añadir a Estudios»: guarda la tarea y, si es un examen, ofrece crear su plan de repaso.
async function enviarTareaEstudios(formulario) {
  const datos = leerFormularioEstudios(formulario);
  const primerCampoErroneo = mostrarErroresFormulario(formulario, validarDatosTarea(datos));
  if (primerCampoErroneo) {
    primerCampoErroneo.focus();
    return;
  }
  const tarea = await crearTarea(datos);
  claveFocoPendiente = 'estudios-titulo';
  mostrarNotificacion(`Añadida a Estudios: «${tarea.titulo}».`);
  if (tarea.tipo !== TIPO_EXAMEN) return;
  const crear = await preguntarOpciones({
    titulo: 'Plan de repaso',
    texto: `¿Creamos un plan de repaso para «${tarea.titulo}»? Es una lista de temas con casilla (a prueba).`,
    opciones: [{ valor: true, texto: 'Crear plan de repaso', primario: true }],
    textoCancelar: 'Ahora no'
  });
  if (crear !== true) return;
  await crearPlanRepaso(tarea.id);
  // El plan vive en «Esta semana» y el formulario está en «Tareas»: el foco cruza de parte
  irASubpestana('estudios', 'semana', `nuevo-tema-${tarea.id}`);
  const entraEnExamenes = examenesProximos([tarea], obtenerHoy()).length > 0;
  if (!entraEnExamenes) mostrarNotificacion('Plan creado. Aparecerá en «Exámenes» cuando falten 30 días o menos.');
}

// Recibe el botón «Crear plan de repaso» de un examen.
async function crearPlanDesdeBoton(boton) {
  claveFocoPendiente = `nuevo-tema-${boton.dataset.tarea}`;
  await crearPlanRepaso(boton.dataset.tarea);
}

// Recibe el formulario «Nuevo tema» y lo añade al plan.
async function enviarTemaRepaso(formulario) {
  const texto = formulario.elements.texto.value;
  if (!texto.trim()) {
    formulario.elements.texto.focus();
    return;
  }
  claveFocoPendiente = `nuevo-tema-${formulario.dataset.tarea}`;
  await anadirTemaRepaso(formulario.dataset.tarea, texto);
}

// Recibe la casilla de un tema y lo marca o desmarca.
async function alMarcarTema(casilla) {
  const [tareaId, temaId] = casilla.dataset.temaMarcar.split('|');
  await alternarTemaRepaso(tareaId, temaId);
}

// Recibe el botón «✕» de un tema y lo quita.
async function quitarTemaDesdeBoton(boton) {
  claveFocoPendiente = `nuevo-tema-${boton.dataset.tarea}`;
  await quitarTemaRepaso(boton.dataset.tarea, boton.dataset.tema);
}

// Recibe el botón «Poner nota» o «Cambiar» y abre su campo.
function empezarPonerNota(boton) {
  estadoEstudios.poniendoNota = boton.dataset.tarea;
  claveFocoPendiente = `nota-${boton.dataset.tarea}`;
  programarRepintado();
}

// Cierra el campo de la nota sin guardar.
function cancelarNota() {
  claveFocoPendiente = `poner-nota-${estadoEstudios.poniendoNota}`;
  estadoEstudios.poniendoNota = null;
  programarRepintado();
}

// Recibe el formulario de la nota; la guarda si es válida («7,5» o «7.5», de 0 a 10).
async function enviarNota(formulario) {
  const decimas = leerNota(formulario.elements.nota.value);
  if (decimas === null) {
    mostrarErrorEnLinea(formulario, formulario.elements.nota, 'Escribe una nota de 0 a 10 con un decimal como mucho, por ejemplo 7,5.');
    return;
  }
  claveFocoPendiente = `poner-nota-${formulario.dataset.tarea}`;
  estadoEstudios.poniendoNota = null;
  await guardarNotaDeTarea(formulario.dataset.tarea, decimas);
  mostrarNotificacion(`Nota guardada: ${formatearNota(decimas)}.`);
}

// Recibe el botón «Quitar nota» y la quita.
async function quitarNotaDesdeBoton(boton) {
  claveFocoPendiente = `poner-nota-${boton.dataset.tarea}`;
  estadoEstudios.poniendoNota = null;
  await quitarNota(boton.dataset.tarea);
}

// Recibe el botón de filtro de la lista de tareas y lo aplica.
function elegirFiltroTareasEstudios(boton) {
  estadoEstudios.filtroTareas = boton.dataset.filtro;
  claveFocoPendiente = boton.dataset.claveFoco;
  programarRepintado();
}

// Recibe el botón «Por asignatura» o «Por fecha» de «Hechas»; aplica ese orden y lo recuerda en este dispositivo.
function elegirOrdenHechas(boton) {
  estadoEstudios.ordenHechas = boton.dataset.orden;
  guardarPreferenciaDeDispositivo(PREFERENCIA_ORDEN_HECHAS, boton.dataset.orden);
  claveFocoPendiente = boton.dataset.claveFoco;
  programarRepintado();
}

// Recibe la casilla de una tarea hecha que se desmarca: vuelve a pendiente.
async function alDesmarcarTareaEstudios(casilla) {
  if (casilla.checked) return;
  await deshacerTareaHecha({ tareaId: casilla.dataset.estudiosDesmarcar, copiaHechaId: null, fechaAnterior: null });
}

// Recibe el botón «Editar» de una tarea de Estudios y abre su formulario.
function empezarEditarTareaEstudios(boton) {
  estadoEstudios.editandoTarea = boton.dataset.tarea;
  claveFocoPendiente = `editar-estudios-${boton.dataset.tarea}-titulo`;
  programarRepintado();
}

// Cierra el formulario de edición sin guardar.
function cancelarEditarTareaEstudios() {
  claveFocoPendiente = `editar-estudios-${estadoEstudios.editandoTarea}`;
  estadoEstudios.editandoTarea = null;
  programarRepintado();
}

// Recibe el formulario de edición y guarda los cambios.
async function guardarEdicionTareaEstudios(formulario) {
  const datos = leerFormularioEstudios(formulario);
  const primerCampoErroneo = mostrarErroresFormulario(formulario, validarDatosTarea(datos));
  if (primerCampoErroneo) {
    primerCampoErroneo.focus();
    return;
  }
  claveFocoPendiente = `editar-estudios-${formulario.dataset.tarea}`;
  estadoEstudios.editandoTarea = null;
  await editarTareaEstudios(formulario.dataset.tarea, datos);
  mostrarNotificacion('Tarea guardada.');
}

/* ----- Detalle de las barras: elegir semana (M-09) ----- */

// Recibe la columna, «anterior», «siguiente» o «Cerrar» de «Entregas por semana»; elige esa semana o cierra su detalle.
function elegirSemanaEntregas(boton) {
  if (botonDesactivado(boton)) return;   // «anterior»/«siguiente» sin destino: nada cambia, no hace falta repintar
  estadoEstudios.semanaEntregas = valorTrasPulsarColumna(boton, estadoEstudios.semanaEntregas);
  programarRepintado();
}

// Lo mismo en «Cumplir a tiempo».
function elegirSemanaCumplir(boton) {
  if (botonDesactivado(boton)) return;   // «anterior»/«siguiente» sin destino: nada cambia, no hace falta repintar
  estadoEstudios.semanaCumplir = valorTrasPulsarColumna(boton, estadoEstudios.semanaCumplir);
  programarRepintado();
}

/* ----- Descartadas: ver las ocultas y recuperar ----- */

// Abre o cierra la lista de las descartadas ocultas («Ver ocultas (N)»).
function alternarVerOcultas() {
  estadoEstudios.viendoOcultas = !estadoEstudios.viendoOcultas;
  claveFocoPendiente = 'ver-ocultas';
  programarRepintado();
}

// Recibe el botón «Recuperar» de una tarea descartada y la devuelve a las listas.
async function recuperarTareaDesdeBoton(boton) {
  const tarea = await store.get(COLECCION_TAREAS, boton.dataset.tarea);
  if (!tarea) return;
  claveFocoPendiente = `filtro-estudios-${estadoEstudios.filtroTareas}`;
  await recuperarTarea(tarea.id);
  mostrarNotificacion(`Recuperada: «${tarea.titulo}».`);
}

// Recibe el id de la tarea que desaparece; si se estaba editando aquí, cierra el formulario y lleva el foco al
// principio de la lista.
function cerrarEdicionEnEstudios(tareaId) {
  if (estadoEstudios.editandoTarea !== tareaId) return;
  estadoEstudios.editandoTarea = null;
  claveFocoPendiente = `filtro-estudios-${estadoEstudios.filtroTareas}`;
}

registrarSeccion({
  id: 'estudios', titulo: 'Estudios', orden: 2, vista: vistaEstudios, subpestanas: SUBPESTANAS_ESTUDIOS,
  // avisos: «Archivos por revisar: N» arriba de Hoy (39b-carpetas-pendientes.js)
  paraHoy: { resumen: htmlResumenEstudios, avisos: htmlAvisoHoyPorRevisar },
  calendario: {
    colecciones: [COLECCION_ASIGNATURAS],
    tituloDeTarea: tituloDeTareaConAsignatura,
    extrasDeTareas: parejasEnCanvasParaElCalendario,
    alTerminarEnvio: apuntarFantasmasTrasElCalendario
  },
  ajustes: {
    bloques: { estudios: (datos) => htmlAsignaturasAjustes(datos.asignaturas, datos.tasks) + htmlReglasTipo() },
    enFuentes: (ajustes) => htmlEstadoPracticas(ajustes, 'estado-practicas-ajustes')
  },
  copia: { convertirDesdeVersion: convertirCopiaAntiguaDeEstudios },
  enganches: {
    prepararDatos: apartarUnidas,          // Las del Excel unidas a una de Canvas no salen en las listas
    ocultarTarea: estaUnidaAlExcel,
    marcasEnResumen: marcasDeEstudiosEnResumen,   // «También en Canvas» en el resumen .md
    alQuitarTarea: cerrarEdicionEnEstudios,
    limpiarAlBorrarTarea: quitarNotaDeTareaBorrada,
    alRestaurarAjustes: descartarBorradorReglas,
    sincronizar: sincronizarDesdeCabecera,
    alPintar: aplicarBusquedaCarpetas,     // El buscador de las carpetas filtra en la página: se vuelve a aplicar (39c)
    alCerrarDesplegables: olvidarDesplegablesCarpetasDentro,   // Grupos y «Detalles» de dentro, olvidados (39c)
    alAbrirTarjeta: alAbrirTarjetaCarpetas // Con una búsqueda escrita, se abren los grupos con resultados (39c)
  }
});
registrarAcciones({
  'crear-asignatura-de-fuente': crearAsignaturaDesdeBoton,
  'filtrar-asignatura': elegirAsignatura,
  'abrir-anadir-estudios': () => alternarAnadirEstudios(),
  'editar-alias': empezarEditarAlias,
  'cancelar-alias': () => cancelarAlias(),
  'quitar-filtro-asignatura': () => quitarFiltroAsignatura(),
  'crear-plan-repaso': crearPlanDesdeBoton,
  'quitar-tema': quitarTemaDesdeBoton,
  'poner-nota': empezarPonerNota,
  'cancelar-nota': () => cancelarNota(),
  'quitar-nota': quitarNotaDesdeBoton,
  'filtrar-tareas-estudios': elegirFiltroTareasEstudios,
  'ordenar-hechas': elegirOrdenHechas,
  'editar-tarea-estudios': empezarEditarTareaEstudios,
  'cancelar-editar-tarea-estudios': () => cancelarEditarTareaEstudios(),
  'recuperar-tarea': recuperarTareaDesdeBoton,
  'ver-ocultas': () => alternarVerOcultas(),
  'elegir-semana-entregas': elegirSemanaEntregas,
  'elegir-semana-cumplir': elegirSemanaCumplir
});
registrarFormularios({
  'form-estudios': enviarTareaEstudios,
  'tema-repaso': enviarTemaRepaso,
  'nota': enviarNota,
  'editar-tarea-estudios': guardarEdicionTareaEstudios,
  'alias': enviarAlias,
  'asignar-asignatura': enviarAsignarAsignatura
});
registrarCambio('input[data-tema-marcar]', alMarcarTema);
registrarCambio('input[data-estudios-desmarcar]', alDesmarcarTareaEstudios);
