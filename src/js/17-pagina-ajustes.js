/* ----- Página Ajustes ----- */

// Recibe un enlace de ENLACES y su dirección guardada; devuelve el botón «Abrir» (en otra pestaña) o '' si no hay una
// dirección válida (el campo vacío es «sin enlazar»). Es la única puerta para abrir estos enlaces: ya no hay menú «Enlaces».
function htmlAbrirEnlace(enlace, direccionGuardada) {
  const direccion = direccionGuardada && validarURL(direccionGuardada);
  if (!direccion) return '';
  return `<a class="boton" href="${escaparHTML(direccion)}" target="_blank" rel="noopener"
    aria-label="Abrir ${escaparHTML(enlace.nombre)} en otra pestaña">Abrir</a>`;
}

// Recibe los ajustes guardados y devuelve el HTML del formulario de enlaces.
// estadoPracticas: lo que ponen las secciones bajo «Tu nombre en el Excel» (HTML; Estudios: ver htmlEstadoPracticas).
// calendarioCanvas: nombre o id del calendario de Canvas en Google Calendar ('' = el único con «Canvas» en el nombre).
// carpetaAula: nombre de la carpeta del aula en OneDrive ('' = no se vigila).
function htmlFormularioEnlaces(enlacesGuardados, nombreExcel = '', nombreAlumno = '', estadoPracticas = '', calendarioCanvas = '', carpetaAula = '') {
  const campos = ENLACES.map((enlace) => `
    <div class="campo">
      <label for="enlace-${enlace.id}">${escaparHTML(enlace.etiqueta || enlace.nombre)}</label>
      <div class="campo-con-boton">
        <input type="url" id="enlace-${enlace.id}" name="${enlace.id}" value="${escaparHTML(enlacesGuardados[enlace.id] || '')}"
          placeholder="https://…" inputmode="url" autocomplete="off" aria-describedby="ayuda-enlaces${enlace.ayuda ? ` ayuda-enlace-${enlace.id}` : ''}">
        ${htmlAbrirEnlace(enlace, enlacesGuardados[enlace.id])}
      </div>
      ${enlace.ayuda ? `<p class="ayuda" id="ayuda-enlace-${enlace.id}">${escaparHTML(enlace.ayuda)}</p>` : ''}
    </div>`).join('');
  return `
    <section class="tarjeta" aria-labelledby="titulo-enlaces">
      <h2 id="titulo-enlaces">Enlaces</h2>
      <p class="apagado" id="ayuda-enlaces">Direcciones completas que empiecen por https://. Deja un campo vacío para quitar el enlace.</p>
      <form class="formulario" id="form-enlaces" novalidate>
        ${campos}
        <div class="campo">
          <label for="nombre-excel">Nombre del fichero del Excel (para leerlo solo)</label>
          <input type="text" id="nombre-excel" name="nombreExcel" value="${escaparHTML(nombreExcel)}" autocomplete="off"
            aria-describedby="ayuda-nombre-excel">
          <p class="ayuda" id="ayuda-nombre-excel">Solo funciona dentro de claude.ai con el conector de Microsoft 365. El panel lee la hoja Agenda y nunca escribe en el Excel. Vacío = lectura a mano.</p>
        </div>
        <div class="campo">
          <label for="nombre-alumno-excel">Tu nombre en el Excel (para leer tus prácticas)</label>
          <input type="text" id="nombre-alumno-excel" name="nombreAlumnoExcel" value="${escaparHTML(nombreAlumno)}" autocomplete="off"
            aria-describedby="ayuda-nombre-alumno-excel">
          <p class="ayuda" id="ayuda-nombre-alumno-excel">Tal como sale en la columna de alumnos de las hojas de prácticas. Solo se lee tu fila; los nombres de tus compañeros no se guardan.</p>
          ${estadoPracticas}
        </div>
        <div class="campo">
          <label for="calendario-canvas">Calendario de Canvas en Google Calendar (opcional)</label>
          <input type="text" id="calendario-canvas" name="calendarioCanvas" value="${escaparHTML(calendarioCanvas)}" autocomplete="off"
            aria-describedby="ayuda-calendario-canvas">
          <p class="ayuda" id="ayuda-calendario-canvas">Mejor el nombre del calendario, tal como sale en Google Calendar. Vacío = el único calendario con «Canvas» en el nombre. Solo funciona dentro de claude.ai con el conector de Google Calendar, y solo se lee.</p>
        </div>
        <div class="campo">
          <label for="carpeta-aula">Carpeta del aula</label>
          <input type="text" id="carpeta-aula" name="carpetaAula" value="${escaparHTML(carpetaAula)}" autocomplete="off"
            aria-describedby="ayuda-carpeta-aula">
          <p class="ayuda" id="ayuda-carpeta-aula">El nombre de la carpeta compartida de la clase tal como está en el OneDrive del profesor (el que sale en la ruta de sus archivos), no el que ves tú desde tu cuenta, que puede ser más largo. Solo el nombre, sin la ruta. Se avisa de lo que cambie dentro; no se abre ningún archivo. Microsoft puede tardar horas en encontrar un archivo recién subido. Vacío = no se vigila. Solo funciona dentro de claude.ai con el conector de Microsoft 365.</p>
        </div>
        <button type="submit" class="boton boton-primario">Guardar enlaces</button>
      </form>
    </section>`;
}

// Días de la semana en el orden del desplegable (de lunes a domingo), como los devuelve diaDeLaSemana()
const ORDEN_DIAS_DESPLEGABLE = [1, 2, 3, 4, 5, 6, DOMINGO];
const PATRON_ENTERO = /^\d+$/;

// Recibe la definición de un ajuste y su valor; devuelve su campo: número, nota («5,0») o desplegable de día.
function htmlEntradaAjuste(definicion, valor) {
  const id = definicion.id;
  const comunes = `id="ajuste-${id}" name="${id}" data-clave-foco="ajuste-${id}" aria-describedby="ayuda-ajuste-${id} error-ajuste-${id}"`;
  if (definicion.clase === CLASE_DIA) {
    const opciones = ORDEN_DIAS_DESPLEGABLE.map((dia) => `<option value="${dia}"${dia === valor ? ' selected' : ''}>${DIAS_SEMANA[dia]}</option>`).join('');
    return `<select ${comunes}>${opciones}</select>`;
  }
  if (definicion.clase === CLASE_NOTA) {
    return `<input type="text" ${comunes} inputmode="decimal" autocomplete="off" value="${formatearNota(valor)}">`;
  }
  return `<input type="number" ${comunes} inputmode="numeric" min="${definicion.minimo}" max="${definicion.maximo}" step="1" value="${valor}">
    <span class="apagado">${escaparHTML(definicion.unidad)}</span>`;
}

// Recibe la definición de un ajuste; devuelve su bloque: nombre (con «Cambiado» si no es el de por defecto),
// campo, botón «Valor por defecto», descripción con mínimo y máximo, y el hueco del error.
function htmlAjuste(definicion) {
  const id = definicion.id;
  const valor = valorAjuste(id);
  const cambiado = valor !== definicion.porDefecto;
  const rango = definicion.clase === CLASE_DIA ? 'Cualquier día de la semana.'
    : `De ${describirValorAjuste(definicion, definicion.minimo)} a ${describirValorAjuste(definicion, definicion.maximo)}.`;
  return `
    <div class="ajuste campo">
      <label for="ajuste-${id}">${escaparHTML(definicion.nombre)}${cambiado ? ' <span class="chip">Cambiado</span>' : ''}</label>
      <div class="ajuste-fila">
        ${htmlEntradaAjuste(definicion, valor)}
        <button type="button" class="boton" data-accion="ajuste-por-defecto" data-ajuste="${id}" data-clave-foco="por-defecto-${id}"
          aria-label="Valor por defecto de «${escaparHTML(definicion.nombre)}»: ${escaparHTML(describirValorAjuste(definicion, definicion.porDefecto))}">Valor por defecto (${escaparHTML(describirValorAjuste(definicion, definicion.porDefecto))})</button>
      </div>
      <p class="ayuda" id="ayuda-ajuste-${id}">${escaparHTML(definicion.descripcion)} ${rango}</p>
      <p class="error-campo" id="error-ajuste-${id}" data-error="${id}" hidden></p>
    </div>`;
}

// Recibe el id de un grupo; devuelve su tarjeta con un formulario para todos sus ajustes.
function htmlGrupoAjustes(grupoId) {
  const grupo = GRUPOS_AJUSTES.find((candidato) => candidato.id === grupoId);
  const definiciones = DEFINICION_AJUSTES.filter((definicion) => definicion.grupo === grupoId);
  return `
    <section class="tarjeta" aria-labelledby="titulo-ajustes-grupo">
      <h2 id="titulo-ajustes-grupo" tabindex="-1">${escaparHTML(grupo.nombre)}</h2>
      <form class="formulario formulario-ajustes" data-formulario="ajustes-grupo" data-grupo="${grupoId}" novalidate>
        ${definiciones.map(htmlAjuste).join('')}
        <button type="submit" class="boton boton-primario">Guardar ajustes de ${escaparHTML(grupo.nombre)}</button>
      </form>
    </section>`;
}

// Devuelve la tarjeta «Restaurar todo».
function htmlRestaurarTodo() {
  return `
    <section class="tarjeta" aria-labelledby="titulo-restaurar-ajustes">
      <h2 id="titulo-restaurar-ajustes">Restaurar todo</h2>
      <p class="apagado">Vuelve a los valores y reglas por defecto de todos los grupos. Los enlaces no se tocan.</p>
      <button type="button" class="boton" data-accion="restaurar-ajustes" data-clave-foco="restaurar-ajustes">Restaurar todo…</button>
    </section>`;
}

// Recibe los datos y el grupo abierto (la subpestaña que da el núcleo, ver 36-subpestanas.js); devuelve la página
// Ajustes de ese grupo. La barra de grupos la pinta el núcleo.
async function vistaAjustes(datos, id, grupo) {
  const ajustes = documentoDeAjustes(datos.ajustes);
  // «Este dispositivo» no es como los demás: no se guarda con los datos (ver 32-tamano-texto.js)
  if (grupo === GRUPO_AJUSTES_DISPOSITIVO) {
    return {
      cabecera: '<h1>Ajustes</h1><div class="subtitulo">Solo para este dispositivo: no se guardan con tus datos ni viajan en la copia de seguridad.</div>',
      cuerpo: [htmlTamanoTexto(), htmlTemaYModo()].join('')
    };
  }
  // Fuentes lleva además el formulario de los enlaces; las secciones añaden sus bloques (Estudios: asignaturas y
  // reglas de tipo) y lo suyo dentro de ese formulario (Estudios: cómo fue la última lectura de tus prácticas)
  const extra = {
    fuentes: () => htmlFormularioEnlaces(ajustes.enlaces || {}, ajustes.nombreExcel || '', ajustes.nombreAlumnoExcel || '',
      htmlDeSeccionesEnFuentes(ajustes), ajustes.calendarioCanvas || '', ajustes.carpetaAula || '')
  }[grupo];
  return {
    cabecera: '<h1>Ajustes</h1><div class="subtitulo">Iguales desde cualquier página. Se guardan con tus datos y viajan en la copia de seguridad.</div>',
    cuerpo: [htmlGrupoAjustes(grupo), extra ? extra() : '', bloquesDeAjustesDeSecciones(grupo, datos, ajustes),
      htmlRestaurarTodo()].join('')
  };
}

/* ----- Página Ajustes: acciones ----- */

// Recibe la definición de un ajuste y el texto escrito; devuelve el valor (entero; la nota, en décimas) o null si no se entiende.
function leerValorAjuste(definicion, texto) {
  if (definicion.clase === CLASE_NOTA) return leerNota(texto);
  const limpio = String(texto).trim();
  return PATRON_ENTERO.test(limpio) ? Number(limpio) : null;
}

// Recibe el formulario de un grupo y los errores [{ id, mensaje }]; los enseña junto a cada campo.
// Devuelve el primer campo con error (o null).
function mostrarErroresAjustes(formulario, errores) {
  let primero = null;
  for (const definicion of DEFINICION_AJUSTES.filter((candidata) => candidata.grupo === formulario.dataset.grupo)) {
    const error = errores.find((candidato) => candidato.id === definicion.id);
    const campo = formulario.elements[definicion.id];
    const mensaje = buscar(`[data-error="${definicion.id}"]`, formulario);
    campo.setAttribute('aria-invalid', String(Boolean(error)));
    mensaje.hidden = !error;
    mensaje.textContent = error ? error.mensaje : '';
    if (error && !primero) primero = campo;
  }
  return primero;
}

// Recibe el formulario de un grupo; si todo es válido guarda sus ajustes, si no marca los campos con error.
async function enviarGrupoAjustes(formulario) {
  const valores = {};
  const errores = [];
  for (const definicion of DEFINICION_AJUSTES.filter((candidata) => candidata.grupo === formulario.dataset.grupo)) {
    const valor = leerValorAjuste(definicion, formulario.elements[definicion.id].value);
    if (valor === null) errores.push({ id: definicion.id, mensaje: definicion.clase === CLASE_NOTA ? 'Escribe una nota como 5 o 5,5.' : 'Escribe un número entero.' });
    else valores[definicion.id] = valor;
  }
  errores.push(...validarValoresAjustes(valores).filter((error) => !errores.some((ya) => ya.id === error.id)));
  const primero = mostrarErroresAjustes(formulario, errores);
  if (primero) {
    primero.focus();
    return;
  }
  await guardarValoresAjustes(valores);
  const grupo = GRUPOS_AJUSTES.find((candidato) => candidato.id === formulario.dataset.grupo);
  mostrarNotificacion(`Ajustes de ${grupo.nombre} guardados.`);
}

// Recibe el botón «Valor por defecto» de un ajuste y lo devuelve a su valor por defecto.
async function ponerAjustePorDefecto(boton) {
  const definicion = definicionAjuste(boton.dataset.ajuste);
  claveFocoPendiente = boton.dataset.claveFoco;
  await guardarValoresAjustes({ [definicion.id]: definicion.porDefecto });
  mostrarNotificacion(`«${definicion.nombre}» vuelve a ${describirValorAjuste(definicion, definicion.porDefecto)}.`);
}

// Tras confirmar, vuelve a los valores y reglas por defecto de todos los grupos.
async function confirmarRestaurarAjustes() {
  const restaurar = await pedirConfirmacion({
    titulo: 'Restaurar todo',
    texto: 'Todos los ajustes y las reglas de tipo vuelven a sus valores por defecto. Los enlaces se quedan como están.',
    aceptar: 'Restaurar todo'
  });
  if (!restaurar) return;
  avisarSeccionesAlRestaurarAjustes();  // Estudios olvida el borrador de las reglas de tipo
  claveFocoPendiente = 'restaurar-ajustes';
  await restaurarTodosLosAjustes();
  mostrarNotificacion('Ajustes restaurados a sus valores por defecto.');
}

registrarVista('ajustes', vistaAjustes);
registrarAcciones({
  'ajuste-por-defecto': ponerAjustePorDefecto,
  'restaurar-ajustes': () => confirmarRestaurarAjustes()
});
registrarFormularios({ 'form-enlaces': guardarEnlaces, 'ajustes-grupo': enviarGrupoAjustes });
