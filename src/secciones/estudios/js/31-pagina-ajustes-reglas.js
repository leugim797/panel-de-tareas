/* ----- Página Ajustes › Estudios: reglas de tipo y evaluable ----- */

// Lo que el usuario está haciendo con las reglas (no se guarda hasta pulsar «Guardar reglas»)
const estadoReglas = {
  borrador: null,          // { reglas, canvasEvaluable } mientras se añaden o quitan filas sin guardar (null = lo guardado)
  prueba: { titulo: '', fuente: FUENTE_EXCEL, resultado: '' }   // Lo último de «Probar con un título»
};
const NOMBRE_FUENTE_PRUEBA = { [FUENTE_EXCEL]: 'Excel', [FUENTE_CANVAS]: 'Canvas' };

// Devuelve las reglas y la casilla de Canvas que se ven en pantalla: el borrador o, si no hay, lo guardado.
function reglasEnPantalla() {
  return estadoReglas.borrador || { reglas: reglasTipoActuales(), canvasEvaluable: canvasEsEvaluable() };
}

// Olvida los cambios sin guardar de las reglas.
function descartarBorradorReglas() {
  estadoReglas.borrador = null;
}

// Recibe una regla y su posición; devuelve su fila: palabras, tipo, evaluable y «Quitar».
function htmlFilaRegla(regla, indice) {
  const numero = indice + 1;
  return `
    <li class="regla" data-regla-id="${escaparHTML(regla.id)}">
      <span class="regla-numero">Regla ${numero}</span>
      <div class="campo">
        <label for="regla-palabras-${indice}">Si el título contiene (palabras en orden)</label>
        <input type="text" id="regla-palabras-${indice}" name="palabras-${indice}" value="${escaparHTML(regla.palabras.join(' '))}"
          autocomplete="off" data-clave-foco="regla-palabras-${indice}" aria-describedby="error-regla-${indice}">
      </div>
      <div class="campo">
        <label for="regla-tipo-${indice}">Tipo</label>
        <select id="regla-tipo-${indice}" name="tipo-${indice}">${htmlOpcionesTipo(regla.tipo)}</select>
      </div>
      <label class="casilla"><input type="checkbox" name="evaluable-${indice}" ${regla.evaluable ? 'checked' : ''}><span>Evaluable</span></label>
      <button type="button" class="boton" data-accion="quitar-regla" data-indice="${indice}" aria-label="Quitar la regla ${numero}">Quitar</button>
      <p class="error-campo" id="error-regla-${indice}" data-error-regla="${indice}" hidden></p>
    </li>`;
}

// Devuelve el bloque «Reglas de tipo y evaluable» con su formulario y «Probar con un título».
function htmlReglasTipo() {
  const { reglas, canvasEvaluable } = reglasEnPantalla();
  const prueba = estadoReglas.prueba;
  const opcionesFuente = Object.entries(NOMBRE_FUENTE_PRUEBA).map(([fuente, nombre]) =>
    `<option value="${fuente}"${fuente === prueba.fuente ? ' selected' : ''}>${nombre}</option>`).join('');
  return `
    <section class="tarjeta" aria-labelledby="titulo-reglas-tipo" data-plegable="reglas-tipo">
      <div class="tarjeta-cabecera"><h2 id="titulo-reglas-tipo">Reglas de tipo y evaluable</h2>
        ${estadoReglas.borrador ? '<span class="chip">Sin guardar</span>' : ''}</div>
      <p class="apagado">Para lo que llega nuevo del Excel o de Canvas; nunca cambian tareas que ya existen. Gana la primera regla que encaja.
        Palabras enteras, sin distinguir mayúsculas ni tildes, y no hace falta que vayan seguidas. Sin regla, lo del Excel es Tarea no evaluable y lo de Canvas, Entrega.</p>
      <form class="formulario" id="form-reglas-tipo" novalidate>
        <ol class="lista-reglas">${reglas.map(htmlFilaRegla).join('') || '<li class="lista-vacia">Sin reglas: todo entra como Tarea (Excel) o Entrega (Canvas).</li>'}</ol>
        <button type="button" class="boton" data-accion="anadir-regla" data-clave-foco="anadir-regla">+ Añadir regla</button>
        <label class="casilla"><input type="checkbox" name="canvasEvaluable" ${canvasEvaluable ? 'checked' : ''}>
          <span>Todo lo de Canvas es evaluable<span class="ayuda">Aunque ninguna regla lo diga.</span></span></label>
        <div class="botones">
          <button type="submit" class="boton boton-primario">Guardar reglas</button>
          <button type="button" class="boton" data-accion="reglas-por-defecto" data-clave-foco="reglas-por-defecto">Restaurar reglas por defecto</button>
        </div>
      </form>
      <form class="formulario-en-linea" id="form-probar-regla" novalidate>
        <div class="campo">
          <label for="probar-titulo">Probar con un título</label>
          <input type="text" id="probar-titulo" name="titulo" value="${escaparHTML(prueba.titulo)}" autocomplete="off"
            placeholder="Test Tema 3 Final" data-clave-foco="probar-titulo" aria-describedby="resultado-prueba-regla">
        </div>
        <div class="campo">
          <label for="probar-fuente">Viene de</label>
          <select id="probar-fuente" name="fuente">${opcionesFuente}</select>
        </div>
        <button type="submit" class="boton">Probar</button>
      </form>
      <p class="resultado-prueba" id="resultado-prueba-regla" aria-live="polite">${escaparHTML(prueba.resultado)}</p>
    </section>`;
}

/* ----- Acciones ----- */

// Recibe el formulario de reglas; devuelve { reglas, canvasEvaluable } tal como están escritas (con filas vacías).
function leerFormularioReglas(formulario) {
  const campos = formulario.elements;
  const reglas = buscarTodos('.regla', formulario).map((fila, indice) => ({
    id: fila.dataset.reglaId,
    palabras: campos[`palabras-${indice}`].value.split(/\s+/).filter(Boolean),
    tipo: campos[`tipo-${indice}`].value,
    evaluable: campos[`evaluable-${indice}`].checked
  }));
  return { reglas, canvasEvaluable: campos.canvasEvaluable.checked };
}

// Recibe una función que cambia la lista de reglas y la clave de foco; la aplica al borrador y repinta.
function cambiarBorradorReglas(cambiar, claveFoco) {
  const borrador = leerFormularioReglas(buscar('#form-reglas-tipo'));
  estadoReglas.borrador = { ...borrador, reglas: cambiar(borrador.reglas) };
  claveFocoPendiente = claveFoco;
  programarRepintado();
}

// Añade una fila vacía al final y lleva allí el foco.
function anadirRegla() {
  const nueva = { id: crearIdUnico(), palabras: [], tipo: TIPO_POR_DEFECTO, evaluable: false };
  const indiceNuevo = buscarTodos('#form-reglas-tipo .regla').length;
  cambiarBorradorReglas((reglas) => [...reglas, nueva], `regla-palabras-${indiceNuevo}`);
}

// Recibe el botón «Quitar» de una regla y la quita del borrador (se guarda al pulsar «Guardar reglas»).
function quitarRegla(boton) {
  const indice = Number(boton.dataset.indice);
  cambiarBorradorReglas((reglas) => reglas.filter((_, posicion) => posicion !== indice), 'anadir-regla');
}

// Recibe el formulario de reglas; si todas tienen alguna palabra las guarda, si no marca las vacías.
async function guardarReglasTipo(formulario) {
  const { reglas, canvasEvaluable } = leerFormularioReglas(formulario);
  let primeraVacia = null;
  reglas.forEach((regla, indice) => {
    const vacia = regla.palabras.length === 0;
    const error = buscar(`[data-error-regla="${indice}"]`, formulario);
    error.hidden = !vacia;
    error.textContent = vacia ? 'Escribe al menos una palabra (o quita la regla).' : '';
    formulario.elements[`palabras-${indice}`].setAttribute('aria-invalid', String(vacia));
    if (vacia && !primeraVacia) primeraVacia = formulario.elements[`palabras-${indice}`];
  });
  if (primeraVacia) {
    primeraVacia.focus();
    return;
  }
  descartarBorradorReglas();
  await guardarAjuste({ reglasTipo: reglas, canvasEvaluable });
  mostrarNotificacion('Reglas guardadas. Se aplican a lo que llegue nuevo del Excel o de Canvas.');
}

// Tras confirmar, vuelve a las reglas por defecto.
async function confirmarReglasPorDefecto() {
  const restaurar = await pedirConfirmacion({
    titulo: 'Restaurar reglas por defecto',
    texto: '«test final» y «examen» → Examen evaluable; «trabajo evaluable» → Entrega evaluable; todo lo de Canvas, evaluable.',
    aceptar: 'Restaurar reglas'
  });
  if (!restaurar) return;
  descartarBorradorReglas();
  claveFocoPendiente = 'reglas-por-defecto';
  await restaurarReglasTipo();
  mostrarNotificacion('Reglas por defecto restauradas.');
}

// Recibe un título, su fuente, las reglas y la casilla de Canvas; devuelve la frase con lo que le saldría y por qué.
function describirPruebaRegla(titulo, fuente, reglas, canvasEvaluable) {
  const { tipo, evaluable, indiceRegla } = aplicarReglasTipo(titulo, fuente, reglas, canvasEvaluable);
  const nombreTipo = TIPOS_TAREA.find((candidato) => candidato.id === tipo).nombre;
  const porque = indiceRegla >= 0 ? `por la regla ${indiceRegla + 1} («${reglas[indiceRegla].palabras.join(' ')}»)` : 'ninguna regla encaja';
  const porCanvas = evaluable && fuente === FUENTE_CANVAS && !(indiceRegla >= 0 && reglas[indiceRegla].evaluable)
    ? '; evaluable porque todo lo de Canvas lo es' : '';
  return `«${titulo}» desde ${NOMBRE_FUENTE_PRUEBA[fuente]}: ${nombreTipo} · ${evaluable ? 'evaluable' : 'no evaluable'} (${porque}${porCanvas}).`;
}

// Recibe el formulario «Probar con un título»: dice qué tipo y evaluable le saldría con las reglas que se ven
// en pantalla (también las que aún no se han guardado). Las filas sin palabras no encajan con nada.
function probarRegla(formulario) {
  const titulo = formulario.elements.titulo.value.trim();
  const fuente = formulario.elements.fuente.value;
  if (!titulo) {
    formulario.elements.titulo.focus();
    return;
  }
  const { reglas, canvasEvaluable } = leerFormularioReglas(buscar('#form-reglas-tipo'));
  const resultado = describirPruebaRegla(titulo, fuente, reglas, canvasEvaluable);
  estadoReglas.prueba = { titulo, fuente, resultado };
  // Se escribe directamente (sin repintar) para no perder lo que haya sin guardar en las reglas
  buscar('#resultado-prueba-regla').textContent = resultado;
}

registrarAcciones({
  'anadir-regla': () => anadirRegla(),
  'quitar-regla': quitarRegla,
  'reglas-por-defecto': () => confirmarReglasPorDefecto()
});
registrarFormularios({ 'form-reglas-tipo': guardarReglasTipo, 'form-probar-regla': probarRegla });
