/* =====================================================================
   MOVER UN NOMBRE DE UNA ASIGNATURA A OTRA
   Cuando un nombre del Excel o de Canvas se guardó en la asignatura
   equivocada (A), no se podía arreglar: en la buena (B) no se puede
   añadir («ya es un nombre de A») y en A no se puede quitar (sus tareas
   se duplicarían en la siguiente lectura). «Moverlo de A a B» lo hace en
   un solo paso: quita el nombre de A, lo pone en B, pasa a B las tareas
   que vinieron con ese nombre y recalcula las uniones con Canvas.
   Con «Deshacer» vuelve todo como estaba. Ver DECISIONES.md.
   ===================================================================== */

// De qué fuente es cada campo de nombres (lo contrario de ALIAS_DE_FUENTE)
const FUENTE_DE_CAMPO_ALIAS = { aliasExcel: FUENTE_EXCEL, aliasCanvas: FUENTE_CANVAS };

/* ----- Lógica ----- */

// Recibe una asignatura y un nombre; devuelve en qué campo de nombres de una fuente lo tiene ('aliasExcel' o
// 'aliasCanvas'), o null si no lo tiene ahí (por ejemplo, si es su nombre o su nombre completo: eso no se mueve).
function campoDelAlias(asignatura, alias) {
  const buscado = normalizarNombre(alias);
  return Object.keys(FUENTE_DE_CAMPO_ALIAS)
    .find((campo) => (asignatura[campo] || []).some((suyo) => normalizarNombre(suyo) === buscado)) || null;
}

// Recibe el campo de nombres, el nombre y las tareas; devuelve las tareas que vinieron de esa fuente con ese nombre
// de asignatura (hechas, descartadas y unidas incluidas). Son las que la siguiente lectura buscará con la clave nueva.
function tareasQueVinieronConAlias(campo, alias, tareas) {
  const fuente = FUENTE_DE_CAMPO_ALIAS[campo];
  const buscado = normalizarNombre(alias);
  return tareas.filter((tarea) => tarea.origen === fuente && tarea.asignaturaEnFuente
    && normalizarNombre(tarea.asignaturaEnFuente) === buscado);
}

// Recibe una tarea que vino con el nombre que se mueve, la asignatura de origen y la de destino; dice si cambia de
// asignatura: la de A (o sin asignatura) pasa a B; la que pusiste a mano en otra asignatura se queda donde la pusiste.
function cambiaDeAsignaturaAlMover(tarea, origen, destino) {
  return !tarea.asignatura || (tarea.asignatura === origen.id && origen.id !== destino.id);
}

// Recibe el nombre, el id de la asignatura de origen, el de destino, las asignaturas y las tareas; devuelve el plan
// { ok: true, alias, campo, origen, destino, cambian: [tareas que pasan a B], seQuedan: [tareas que se quedan en la
// asignatura que les pusiste a mano] } o { ok: false, motivo }.
function planearMoverAlias(alias, origenId, destinoId, asignaturas, tareas) {
  const origen = asignaturas.find((asignatura) => asignatura.id === origenId);
  const destino = asignaturas.find((asignatura) => asignatura.id === destinoId);
  if (!origen || !destino) return { ok: false, motivo: 'Elige a qué asignatura se mueve.' };
  if (origen.id === destino.id) return { ok: false, motivo: 'Elige otra asignatura: ya es de esta.' };
  const campo = campoDelAlias(origen, alias);
  if (!campo) return { ok: false, motivo: `«${alias}» ya no es un nombre de ${origen.nombre} en el Excel ni en Canvas.` };
  const nombreGuardado = origen[campo].find((suyo) => normalizarNombre(suyo) === normalizarNombre(alias));
  const vinieron = tareasQueVinieronConAlias(campo, nombreGuardado, tareas);
  return {
    ok: true, alias: nombreGuardado, campo, origen, destino,
    cambian: vinieron.filter((tarea) => cambiaDeAsignaturaAlMover(tarea, origen, destino)),
    seQuedan: vinieron.filter((tarea) => !cambiaDeAsignaturaAlMover(tarea, origen, destino))
  };
}

// Recibe una lista de nombres, uno que se quita y uno que se pone (o null); devuelve la lista nueva, sin repetidos.
function cambiarNombreEnLista(nombres, quitar, poner) {
  const sinEl = (nombres || []).filter((nombre) => normalizarNombre(nombre) !== normalizarNombre(quitar || ''));
  return poner ? separarPorComas([...sinEl, poner].join(',')) : sinEl;
}

// Recibe el plan de planearMoverAlias; lo ejecuta en un solo lote: quita el nombre de A, lo pone en B, pasa a B las
// tareas que cambian y deja a todas las que vinieron con ese nombre la clave que calculará la siguiente lectura (así no
// se duplican, tampoco las que pusiste a mano en otra asignatura). Después recalcula las uniones con Canvas.
// Devuelve el registro para deshacerlo { alias, campo, origenId, destinoId, tareas: [{ id, asignatura, claveFuente }] }.
async function moverAlias(plan) {
  const { alias, campo, origen, destino } = plan;
  const registro = { alias, campo, origenId: origen.id, destinoId: destino.id, tareas: [] };
  await ejecutarEnLote(async () => {
    const [origenAhora, destinoAhora] = await Promise.all([store.get(COLECCION_ASIGNATURAS, origen.id), store.get(COLECCION_ASIGNATURAS, destino.id)]);
    await store.update(COLECCION_ASIGNATURAS, origen.id, { [campo]: cambiarNombreEnLista(origenAhora[campo], alias, null) });
    await store.update(COLECCION_ASIGNATURAS, destino.id, { [campo]: cambiarNombreEnLista(destinoAhora[campo], alias, alias) });
    for (const tarea of [...plan.cambian, ...plan.seQuedan]) {
      registro.tareas.push({ id: tarea.id, asignatura: tarea.asignatura || null, claveFuente: tarea.claveFuente || null });
      const cambios = { claveFuente: calcularClaveFuente(destino.id, textoDeClave(tarea)) };
      if (cambiaDeAsignaturaAlMover(tarea, origen, destino)) cambios.asignatura = destino.id;
      await store.update(COLECCION_TAREAS, tarea.id, cambios);
    }
    await guardarUnionesCanvas();
  });
  return registro;
}

// Recibe el registro de moverAlias; lo deshace en un solo lote: el nombre vuelve a A (y sale de B), las tareas
// recuperan su asignatura y su clave, y se recalculan las uniones.
async function deshacerMoverAlias(registro) {
  const { alias, campo, origenId, destinoId } = registro;
  await ejecutarEnLote(async () => {
    const [origen, destino] = await Promise.all([store.get(COLECCION_ASIGNATURAS, origenId), store.get(COLECCION_ASIGNATURAS, destinoId)]);
    if (destino) await store.update(COLECCION_ASIGNATURAS, destinoId, { [campo]: cambiarNombreEnLista(destino[campo], alias, null) });
    if (origen) await store.update(COLECCION_ASIGNATURAS, origenId, { [campo]: cambiarNombreEnLista(origen[campo], alias, alias) });
    for (const { id, asignatura, claveFuente } of registro.tareas) {
      if (await store.get(COLECCION_TAREAS, id)) await store.update(COLECCION_TAREAS, id, { asignatura, claveFuente });
    }
    await guardarUnionesCanvas();
  });
}

// Recibe el nombre que no se puede quitar de una asignatura, la asignatura, las asignaturas y las tareas; devuelve el
// id de la asignatura a la que probablemente pertenece (o null): la que le pusiste a mano a una de sus tareas o, si no,
// la otra asignatura cuyo nombre o nombre completo aparece dentro de él (la más larga).
function sugerirDestinoDeAlias(alias, origen, asignaturas, tareas) {
  const campo = campoDelAlias(origen, alias);
  const aMano = campo && tareasQueVinieronConAlias(campo, alias, tareas)
    .find((tarea) => tarea.asignatura && tarea.asignatura !== origen.id && asignaturas.some((asignatura) => asignatura.id === tarea.asignatura));
  if (aMano) return aMano.asignatura;
  const nombre = normalizarNombre(alias);
  const candidatas = asignaturas
    .filter((asignatura) => asignatura.id !== origen.id)
    .map((asignatura) => ({ id: asignatura.id, largo: Math.max(...[asignatura.nombre, asignatura.nombreCompleto].filter(Boolean)
      .map((suyo) => (nombre.includes(normalizarNombre(suyo)) ? normalizarNombre(suyo).length : 0))) }))
    .filter((candidata) => candidata.largo > 0)
    .sort((a, b) => b.largo - a.largo);
  return candidatas.length ? candidatas[0].id : null;
}

/* ----- Interfaz ----- */

// Recibe una tarea; devuelve «Título» (10 nov), o sin fecha, para nombrarla en un aviso.
function describirTareaCorta(tarea) {
  return `«${tarea.titulo}»${tarea.fecha ? ` (${formatearFechaCorta(tarea.fecha)})` : ''}`;
}

// Recibe una lista de tareas; devuelve cómo nombrarlas en un aviso: hasta 3 con título y fecha, y «y N más».
function describirTareasCortas(tareas) {
  const MAXIMO_NOMBRADAS = 3;
  const nombradas = tareas.slice(0, MAXIMO_NOMBRADAS).map(describirTareaCorta).join(', ');
  return tareas.length > MAXIMO_NOMBRADAS ? `${nombradas} y ${tareas.length - MAXIMO_NOMBRADAS} más` : nombradas;
}

// Recibe el nombre, la asignatura de origen y la de destino; devuelve el texto del botón: «Moverlo de A a B».
function textoBotonMoverAlias(origen, destino) {
  return `Moverlo de ${origen.nombre} a ${destino.nombre}`;
}

// Recibe el formulario y el HTML de la oferta (o '' para quitarla); la enseña debajo del error del formulario.
function mostrarOfertaMoverAlias(formulario, html) {
  const caja = buscar('[data-oferta-mover]', formulario);
  if (!caja) return;
  caja.innerHTML = html;
  caja.hidden = !html;
}

// Recibe el formulario de una asignatura (B), el choque { alias, otra } y el id de B; si ese nombre es un nombre del
// Excel o de Canvas de la otra asignatura (A), ofrece «Moverlo de A a B» debajo del error. Devuelve el texto que se
// añade al error ('' si no se puede mover: por ejemplo, si es el nombre de A o si B aún no existe).
async function ofrecerMoverDesdeChoque(formulario, choque, destinoId) {
  const destino = destinoId && await store.get(COLECCION_ASIGNATURAS, destinoId);
  if (!destino || !campoDelAlias(choque.otra, choque.alias)) {
    mostrarOfertaMoverAlias(formulario, '');
    return '';
  }
  mostrarOfertaMoverAlias(formulario, `
    <button type="button" class="boton boton-info" data-accion="mover-alias" data-alias="${escaparHTML(choque.alias)}"
      data-origen="${escaparHTML(choque.otra.id)}" data-destino="${escaparHTML(destino.id)}">${escaparHTML(textoBotonMoverAlias(choque.otra, destino))}</button>`);
  return ` Si se guardó en ${choque.otra.nombre} por error, muévelo aquí: sus tareas pasarán a ${destino.nombre}.`;
}

// Recibe el formulario de una asignatura (A) y el nombre en uso { alias, tareas, lista }; devuelve el texto del
// error, que dice qué tareas lo usan y qué pasaría, y enseña debajo «Moverlo de A a B» con un desplegable para
// elegir B (con la asignatura más probable ya elegida). Así nunca es un callejón sin salida.
async function ofrecerMoverDesdeEnUso(formulario, enUso, origenId) {
  const [asignaturas, tareas] = await Promise.all([store.list(COLECCION_ASIGNATURAS), store.list(COLECCION_TAREAS)]);
  const origen = asignaturas.find((asignatura) => asignatura.id === origenId);
  const otras = asignaturas.filter((asignatura) => asignatura.id !== origenId);
  const { alias, lista } = enUso;
  const cuales = `${lista.length === 1 ? '1 tarea usa' : `${lista.length} tareas usan`} este nombre: ${describirTareasCortas(lista)}`;
  if (!origen || otras.length === 0) {
    mostrarOfertaMoverAlias(formulario, '');
    return `No se puede quitar «${alias}»: ${cuales}. Si se quitara, la próxima lectura ${lista.length === 1 ? 'la duplicaría' : 'las duplicaría'}. Crea primero la asignatura a la que pertenece y muévelo allí.`;
  }
  const sugerida = sugerirDestinoDeAlias(alias, origen, asignaturas, tareas);
  const destino = otras.find((asignatura) => asignatura.id === sugerida) || null;
  const id = escaparHTML(origen.id);
  const opciones = otras.map((asignatura) => `<option value="${escaparHTML(asignatura.id)}"${asignatura.id === sugerida ? ' selected' : ''}>${escaparHTML(asignatura.nombre)}</option>`).join('');
  mostrarOfertaMoverAlias(formulario, `
    <div class="campo">
      <label for="mover-alias-destino-${id}">Mover «${escaparHTML(alias)}» a</label>
      <select id="mover-alias-destino-${id}" data-mover-destino>
        ${destino ? '' : '<option value="">Elige una asignatura</option>'}${opciones}</select>
    </div>
    <button type="button" class="boton boton-info" data-accion="mover-alias" data-alias="${escaparHTML(alias)}" data-origen="${id}"
      data-destino="${destino ? escaparHTML(destino.id) : ''}">${escaparHTML(destino ? textoBotonMoverAlias(origen, destino) : 'Moverlo a la asignatura elegida')}</button>`);
  const pasara = destino ? ` Pasará a ${destino.nombre}, con ${lista.length === 1 ? 'su tarea' : 'sus tareas'}.` : '';
  return `No se puede quitar «${alias}» sin más: ${cuales}. Si se quitara, la próxima lectura ${lista.length === 1 ? 'la duplicaría' : 'las duplicaría'}. Muévelo a la asignatura que le corresponde.${pasara}`;
}

// Recibe el desplegable «Mover a»; pone el destino elegido en el botón y su texto («Moverlo de A a B»).
async function alCambiarDestinoMoverAlias(desplegable) {
  const boton = buscar('[data-accion="mover-alias"]', desplegable.closest('[data-oferta-mover]'));
  if (!boton) return;
  const [origen, destino] = await Promise.all([store.get(COLECCION_ASIGNATURAS, boton.dataset.origen),
    desplegable.value ? store.get(COLECCION_ASIGNATURAS, desplegable.value) : null]);
  boton.dataset.destino = desplegable.value;
  boton.textContent = origen && destino ? textoBotonMoverAlias(origen, destino) : 'Moverlo a la asignatura elegida';
}

// Recibe el plan; devuelve las listas del diálogo de confirmación: las tareas que cambian de asignatura y, si hay,
// las que se quedan donde las pusiste a mano. Cada una con su fecha y si está hecha o descartada.
function seccionesConfirmarMoverAlias(plan, asignaturas) {
  const linea = (tarea) => [describirTareaCorta(tarea), tarea.hecha ? 'hecha' : '', tarea.descartada ? 'descartada' : ''].filter(Boolean).join(' · ');
  const secciones = [{ titulo: `Pasan de ${plan.origen.nombre} a ${plan.destino.nombre}`, elementos: plan.cambian.map(linea) }];
  if (plan.seQuedan.length) {
    secciones.push({ titulo: 'Se quedan en la asignatura que les pusiste a mano',
      elementos: plan.seQuedan.map((tarea) => `${linea(tarea)} · en ${nombreAsignatura(asignaturas, tarea.asignatura)}`) });
  }
  return secciones;
}

// Recibe el botón «Moverlo de A a B»: enseña cuántas tareas cambian de asignatura (también las hechas o
// descartadas), pide confirmarlo en la página y lo mueve, con «Deshacer».
async function moverAliasDesdeBoton(boton) {
  const formulario = boton.closest('form');
  const [asignaturas, tareas] = await Promise.all([store.list(COLECCION_ASIGNATURAS), store.list(COLECCION_TAREAS)]);
  const plan = planearMoverAlias(boton.dataset.alias, boton.dataset.origen, boton.dataset.destino, asignaturas, tareas);
  if (!plan.ok) {
    mostrarNotificacion(plan.motivo);
    return;
  }
  const cuantas = plan.cambian.length === 1 ? '1 tarea cambia' : `${plan.cambian.length} tareas cambian`;
  // Diálogo propio de la página (window.confirm no funciona dentro de un Artifact)
  const confirmado = await preguntarOpciones({
    titulo: textoBotonMoverAlias(plan.origen, plan.destino),
    texto: `«${plan.alias}» dejará de ser un nombre de ${plan.origen.nombre} y pasará a ${plan.destino.nombre}. ${cuantas} de asignatura (también las hechas o descartadas). Las uniones con Canvas se recalculan. Se puede deshacer.`,
    secciones: seccionesConfirmarMoverAlias(plan, asignaturas),
    opciones: [{ valor: true, texto: 'Mover', primario: true }]
  });
  if (confirmado !== true) return;
  const registro = await moverAlias(plan);
  if (formulario) {
    // El formulario se cierra (lo guardado ya es lo nuevo) y el foco vuelve al botón que lo abrió
    const asignaturaId = formulario.dataset.asignatura;
    if (estadoAsignaturasAjustes.editando === asignaturaId) {
      estadoAsignaturasAjustes.editando = null;
      claveFocoPendiente = claveFocoDeAsignatura(asignaturaId);
    }
    if (estadoEstudios.editandoAlias === asignaturaId) {
      estadoEstudios.editandoAlias = null;
      claveFocoPendiente = `editar-alias-${asignaturaId}`;
    }
  }
  programarRepintado();
  mostrarNotificacion(`«${plan.alias}» movido de ${plan.origen.nombre} a ${plan.destino.nombre}; ${cuantas} de asignatura.`, {
    texto: 'Deshacer',
    alPulsar: async () => {
      await deshacerMoverAlias(registro);
      mostrarNotificacion(`«${plan.alias}» vuelve a ser de ${plan.origen.nombre}, con sus tareas.`);
    }
  });
}

registrarAcciones({ 'mover-alias': moverAliasDesdeBoton });
registrarCambio('[data-mover-destino]', alCambiarDestinoMoverAlias);
