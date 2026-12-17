/* ----- Cajón: formulario «Nueva tarea» ----- */

// Recibe una repetición y devuelve el valor que la representa en el desplegable («2-dias»).
function valorDeRepeticion(repetir) {
  return `${repetir.cada}-${repetir.unidad}`;
}

// Rellena las opciones del formulario a partir de las constantes (categorías, repeticiones, unidades).
// Se hace desde aquí para no repetir en el HTML listas que ya están en la configuración.
function prepararFormularioNuevaTarea() {
  buscar('#opciones-categoria').innerHTML = CATEGORIAS.map((categoria) => `
    <label><input type="radio" name="categoria" value="${categoria.id}"><span>${escaparHTML(categoria.nombre)}</span></label>`
  ).join('');

  buscar('#nueva-repetir').innerHTML = htmlOpcionesRepetir(null);
  buscar('#nueva-repetir-unidad').innerHTML = htmlOpcionesUnidad(null);
  const campoCada = buscar('#nueva-repetir-cada');
  campoCada.min = REPETICION_MINIMA;
  campoCada.max = REPETICION_MAXIMA;
  campoCada.value = REPETICION_MINIMA;
}

// Recibe la repetición actual (o null) y devuelve las <option> del desplegable «Repetir», con la actual elegida.
// Si la actual no es una de las rápidas, queda elegida «Otro…».
function htmlOpcionesRepetir(repetirActual) {
  const valorActual = !repetirActual ? VALOR_NO_REPETIR
    : REPETICIONES_PREDEFINIDAS.some((r) => valorDeRepeticion(r) === valorDeRepeticion(repetirActual)) ? valorDeRepeticion(repetirActual)
    : VALOR_REPETIR_OTRO;
  const opcion = (valor, texto) =>
    `<option value="${valor}"${valor === valorActual ? ' selected' : ''}>${escaparHTML(texto)}</option>`;
  return [
    opcion(VALOR_NO_REPETIR, 'No se repite'),
    ...REPETICIONES_PREDEFINIDAS.map((repetir) => opcion(valorDeRepeticion(repetir), describirRepeticion(repetir))),
    opcion(VALOR_REPETIR_OTRO, 'Otro…')
  ].join('');
}

// Recibe la unidad elegida (o null) y devuelve las <option> de «días / semanas / meses».
function htmlOpcionesUnidad(unidadActual) {
  return Object.entries(UNIDADES_REPETICION).map(([unidad, nombres]) =>
    `<option value="${unidad}"${unidad === unidadActual ? ' selected' : ''}>${nombres.plural}</option>`).join('');
}

// Recibe un prefijo para los id y la repetición actual (o null); devuelve los campos «Repetir»
// con su «Otro…» (cada N + unidad) y el hueco para el error. Sirve para cualquier formulario de tareas.
function htmlCamposRepetir(prefijo, repetirActual) {
  const esOtro = repetirActual && !REPETICIONES_PREDEFINIDAS.some((r) => valorDeRepeticion(r) === valorDeRepeticion(repetirActual));
  return `
    <div class="campo">
      <label for="${prefijo}-repetir">Repetir</label>
      <select id="${prefijo}-repetir" name="repetir">${htmlOpcionesRepetir(repetirActual)}</select>
    </div>
    <div class="campos-en-linea" data-campo-repetir-otro ${esOtro ? '' : 'hidden'}>
      <div class="campo">
        <label for="${prefijo}-repetir-cada">Cada</label>
        <input type="number" id="${prefijo}-repetir-cada" name="repetirCada" inputmode="numeric"
          min="${REPETICION_MINIMA}" max="${REPETICION_MAXIMA}" value="${esOtro ? repetirActual.cada : REPETICION_MINIMA}"
          aria-describedby="${prefijo}-error-repetir">
      </div>
      <div class="campo">
        <label for="${prefijo}-repetir-unidad">Unidad</label>
        <select id="${prefijo}-repetir-unidad" name="repetirUnidad">${htmlOpcionesUnidad(esOtro ? repetirActual.unidad : null)}</select>
      </div>
      <p class="error-campo" id="${prefijo}-error-repetir" data-error="repetir" hidden></p>
    </div>`;
}

// Recibe una página y marca en el formulario la categoría que le corresponde.
function preseleccionarCategoria(pagina) {
  const categoria = CATEGORIA_POR_PAGINA[pagina] || CATEGORIA_ESTUDIOS;
  const radio = buscar(`#opciones-categoria input[value="${categoria}"]`);
  radio.checked = true;
  actualizarCamposFormulario();
}

// Recibe un formulario de tareas y muestra u oculta los campos que dependen de otros:
// la fecha (casilla «Con fecha»), la repetición «Otro…» y «Es de clase» (solo en Estudios).
// Cada formulario marca esos campos con data-campo-…; si no los tiene, no se hace nada.
function actualizarCamposFormulario(formulario = buscar('#form-nueva-tarea')) {
  const campos = formulario.elements;
  const campoFecha = buscar('[data-campo-fecha]', formulario);
  if (campoFecha && campos.conFecha) {
    campoFecha.hidden = !campos.conFecha.checked;
    if (campos.conFecha.checked && !campos.fecha.value) campos.fecha.value = obtenerHoy();
  }
  const campoOtro = buscar('[data-campo-repetir-otro]', formulario);
  if (campoOtro && campos.repetir) campoOtro.hidden = campos.repetir.value !== VALOR_REPETIR_OTRO;
  const campoDeClase = buscar('[data-campo-es-de-clase]', formulario);
  if (campoDeClase && campos.categoria) campoDeClase.hidden = campos.categoria.value !== CATEGORIA_ESTUDIOS;
  // Formulario de movimientos: cada campo dice en data-campo-tipo para qué tipos sale
  if (campos.tipo) {
    for (const campo of buscarTodos('[data-campo-tipo]', formulario)) {
      campo.hidden = !campo.dataset.campoTipo.split(' ').includes(campos.tipo.value);
    }
  }
}

// Recibe el formulario y devuelve la repetición elegida { cada, unidad }, o null si no se repite.
function leerRepeticionDelFormulario(formulario) {
  const valor = formulario.elements.repetir.value;
  if (valor === VALOR_NO_REPETIR) return null;
  if (valor === VALOR_REPETIR_OTRO) {
    return { cada: Number(formulario.elements.repetirCada.value), unidad: formulario.elements.repetirUnidad.value };
  }
  const [cada, unidad] = valor.split('-');
  return { cada: Number(cada), unidad };
}

// Recibe el formulario y devuelve sus datos como objeto { titulo, categoria, fecha, repetir, esDeClase }.
function leerFormularioNuevaTarea(formulario) {
  const campos = formulario.elements;
  return {
    titulo: campos.titulo.value,
    categoria: campos.categoria.value,
    fecha: campos.conFecha.checked ? campos.fecha.value : null,
    repetir: leerRepeticionDelFormulario(formulario),
    esDeClase: campos.esDeClase.checked
  };
}

// Recibe un formulario y la lista de errores de validación; los muestra junto a sus campos
// (o los limpia si no hay). Cada formulario marca sus mensajes con data-error="campo".
// Devuelve el primer campo con error, para llevar allí el foco.
function mostrarErroresFormulario(formulario, errores) {
  // Error de validación → nombre del campo del formulario que se marca
  const campoDeCadaError = {
    titulo: 'titulo', repetir: 'repetirCada', fecha: 'fecha',
    concepto: 'concepto', importe: 'importe', diaPrevisto: 'diaPrevisto', texto: 'texto'
  };
  let primerCampo = null;
  for (const [nombreError, nombreCampo] of Object.entries(campoDeCadaError)) {
    const campo = formulario.elements[nombreCampo];
    const mensaje = buscar(`[data-error="${nombreError}"]`, formulario);
    if (!campo || !mensaje) continue;
    const error = errores.find((candidato) => candidato.campo === nombreError);
    campo.setAttribute('aria-invalid', String(Boolean(error)));
    mensaje.hidden = !error;
    if (error) {
      mensaje.textContent = error.mensaje;
      primerCampo = primerCampo || campo;
    }
  }
  return primerCampo;
}

// Deja el formulario listo para otra tarea, conservando la categoría elegida.
function limpiarFormularioNuevaTarea(formulario) {
  notaEnClasificacion = null;
  buscar('#aviso-clasificar').hidden = true;
  const categoria = formulario.elements.categoria.value;
  formulario.reset();
  buscar(`#opciones-categoria input[value="${categoria}"]`).checked = true;
  buscar('#nueva-repetir-cada').value = REPETICION_MINIMA;
  actualizarCamposFormulario();
}

// Recibe el formulario enviado: valida, guarda la tarea y lo deja listo para la siguiente.
async function enviarFormularioNuevaTarea(formulario) {
  const datos = leerFormularioNuevaTarea(formulario);
  const primerCampoErroneo = mostrarErroresFormulario(formulario, validarDatosTarea(datos));
  if (primerCampoErroneo) {
    primerCampoErroneo.focus();
    return;
  }
  const tarea = await crearTarea(datos);
  const veniaDeLaBandeja = Boolean(notaEnClasificacion);
  if (veniaDeLaBandeja) await store.remove(COLECCION_BANDEJA, notaEnClasificacion);
  limpiarFormularioNuevaTarea(formulario);
  buscar('#nueva-titulo').focus();
  mostrarNotificacion(veniaDeLaBandeja
    ? `Nota clasificada: «${tarea.titulo}» ya es una tarea.`
    : `Tarea añadida: «${tarea.titulo}».`);
}

/* ----- Cajón: clasificar una nota de la bandeja ----- */

// Id de la nota de la bandeja que se está clasificando (null si ninguna)
let notaEnClasificacion = null;

// Recibe el botón «Clasificar» de una nota: lleva su texto al formulario «Nueva tarea».
async function clasificarNota(boton) {
  const nota = await store.get(COLECCION_BANDEJA, boton.dataset.notaId);
  if (!nota) return;
  notaEnClasificacion = nota.id;
  buscar('#aviso-clasificar').hidden = false;
  abrirFormularioNuevaTarea({ titulo: nota.texto });
}

// Deja de clasificar: vacía el formulario y la nota sigue en la bandeja.
function cancelarClasificacion({ moverFoco = true } = {}) {
  limpiarFormularioNuevaTarea(buscar('#form-nueva-tarea'));
  if (moverFoco) buscar('#nueva-titulo').focus();
}

// Recibe el botón «Borrar» de una nota: la quita de la bandeja y ofrece deshacerlo.
async function borrarNotaBandeja(boton) {
  const nota = await store.get(COLECCION_BANDEJA, boton.dataset.notaId);
  if (!nota) return;
  if (notaEnClasificacion === nota.id) cancelarClasificacion({ moverFoco: false });
  await store.remove(COLECCION_BANDEJA, nota.id);
  mostrarNotificacion('Nota borrada.', {
    texto: 'Deshacer',
    alPulsar: () => store.set(COLECCION_BANDEJA, nota.id, nota)
  });
}

registrarAcciones({
  'borrar-nota': borrarNotaBandeja,
  'clasificar-nota': clasificarNota,
  'cancelar-clasificar': () => cancelarClasificacion()
});
registrarFormularios({ 'form-nueva-tarea': enviarFormularioNuevaTarea });
