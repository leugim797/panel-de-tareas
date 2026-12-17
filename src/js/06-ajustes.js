/* =====================================================================
   AJUSTES (un único documento «general» en la colección ajustes)
   Guarda la fecha de la última copia y de las lecturas, los enlaces y los
   ajustes que el usuario puede cambiar (ver DECISIONES.md · Ajustes: paso 5d).
   ===================================================================== */

/* ----- Ajustes que se pueden cambiar: valores por defecto, mínimos y máximos ----- */

// Grupos de la página Ajustes, en el orden del menú (uno por página del panel)
const GRUPO_AJUSTES_DISPOSITIVO = 'dispositivo';
const GRUPOS_AJUSTES = [
  { id: 'fuentes', nombre: 'Fuentes y copias' },
  { id: 'estudios', nombre: 'Estudios' },
  { id: 'proyectos', nombre: 'Proyectos' },
  { id: 'hogar', nombre: 'Hogar' },
  { id: 'hoy', nombre: 'Hoy' },
  // Este no va en la base compartida: son los ajustes de cada navegador (ver 32-tamano-texto.js)
  { id: GRUPO_AJUSTES_DISPOSITIVO, nombre: 'Este dispositivo' }
];
// Clases de ajuste: un número entero, una nota (se guarda en décimas: 50 = 5,0) o un día de la semana (0 = domingo)
const CLASE_NUMERO = 'numero';
const CLASE_NOTA = 'nota';
const CLASE_DIA = 'dia';
// Notas: se guardan como entero en décimas. Las usan la clase de ajuste «nota» y Estudios.
const DECIMAS_POR_PUNTO = 10;              // Las notas se guardan en décimas: 75 = 7,5
const NOTA_MAXIMA_DECIMAS = 100;           // 10,0
const SABADO = 6;                 // Como devuelve diaDeLaSemana(): 0 = domingo (DOMINGO), 1 = lunes… 6 = sábado
const MS_POR_SEGUNDO = 1000;

// Cada ajuste: id (nombre con que se guarda), grupo, nombre, descripción de una línea, valor por defecto,
// mínimo y máximo (incluidos) y unidad. Estos valores por defecto son los «números con nombre» del panel.
const DEFINICION_AJUSTES = [
  { id: 'diasFuenteDesactualizada', grupo: 'fuentes', clase: CLASE_NUMERO, porDefecto: 7, minimo: 1, maximo: 60, unidad: 'días',
    nombre: 'Aviso de fuente sin leer', descripcion: 'A partir de estos días sin leer el Excel o Canvas, la línea de estado de Estudios sale en naranja.' },
  { id: 'diasAvisoCopia', grupo: 'fuentes', clase: CLASE_NUMERO, porDefecto: 7, minimo: 1, maximo: 60, unidad: 'días',
    nombre: 'Recordatorio de copia', descripcion: 'A partir de estos días sin copia de seguridad, el botón de la copia sale en naranja.' },
  { id: 'notaAprobado', grupo: 'estudios', clase: CLASE_NOTA, porDefecto: 50, minimo: 0, maximo: 100, unidad: '',
    nombre: 'Nota de aprobado', descripcion: 'Por debajo de esta nota, las notas y las medias llevan aviso; es la marca de las barras de media.' },
  { id: 'diasProximosEstudios', grupo: 'estudios', clase: CLASE_NUMERO, porDefecto: 7, minimo: 3, maximo: 14, unidad: 'días',
    nombre: 'Próximos días', descripcion: 'Cuántos días (con hoy) enseña el bloque «Próximos días» de Estudios.' },
  { id: 'diasExamenes', grupo: 'estudios', clase: CLASE_NUMERO, porDefecto: 30, minimo: 7, maximo: 90, unidad: 'días',
    nombre: 'Exámenes', descripcion: 'Con cuántos días de antelación aparece un examen en el bloque «Exámenes».' },
  { id: 'diasExamenCerca', grupo: 'estudios', clase: CLASE_NUMERO, porDefecto: 7, minimo: 1, maximo: 30, unidad: 'días',
    nombre: 'Examen cerca', descripcion: 'Cuando falten estos días o menos, la cuenta atrás del examen va en naranja (nunca más que «Exámenes»).' },
  { id: 'semanasCumplirATiempo', grupo: 'estudios', clase: CLASE_NUMERO, porDefecto: 4, minimo: 2, maximo: 12, unidad: 'semanas',
    nombre: 'Semanas de «Cumplir a tiempo»', descripcion: 'Cuántas semanas (con la actual) enseña la gráfica de «Cumplir a tiempo».' },
  { id: 'diasInactividad', grupo: 'proyectos', clase: CLASE_NUMERO, porDefecto: 14, minimo: 3, maximo: 60, unidad: 'días',
    nombre: 'Proyecto inactivo', descripcion: 'Un proyecto en curso con estos días o más sin actividad lleva el aviso «¿Pausar o retomar?».' },
  { id: 'semanasGraficaPasos', grupo: 'proyectos', clase: CLASE_NUMERO, porDefecto: 5, minimo: 2, maximo: 12, unidad: 'semanas',
    nombre: 'Semanas de «Pasos completados»', descripcion: 'Cuántas semanas (con la actual) enseña la gráfica de pasos completados.' },
  { id: 'diaRevisionProyectos', grupo: 'proyectos', clase: CLASE_DIA, porDefecto: DOMINGO, minimo: DOMINGO, maximo: SABADO, unidad: '',
    nombre: 'Día de la revisión semanal', descripcion: 'Ese día la revisión de Proyectos lleva «Toca hoy» y sale el aviso en Hoy. La semana sigue siendo de lunes a domingo.' },
  { id: 'umbralGastoVariable', grupo: 'hogar', clase: CLASE_NUMERO, porDefecto: 80, minimo: 50, maximo: 100, unidad: '%',
    nombre: 'Aviso del gasto variable', descripcion: 'Desde este porcentaje gastado de lo disponible, la barra del gasto variable pasa a naranja.' },
  { id: 'diaRevisionHogar', grupo: 'hogar', clase: CLASE_DIA, porDefecto: DOMINGO, minimo: DOMINGO, maximo: SABADO, unidad: '',
    nombre: 'Día de la revisión de Hogar', descripcion: 'Ese día sale «Toca hoy» para repasar el balance y, desde ese día, se deciden los platos nuevos de la semana.' },
  { id: 'diasProximosHoy', grupo: 'hoy', clase: CLASE_NUMERO, porDefecto: 5, minimo: 3, maximo: 14, unidad: 'días',
    nombre: 'Próximas tareas', descripcion: 'Cuántos días (después de hoy) enseña el bloque «Próximas tareas» de Hoy. También se cambia con el selector del propio bloque.' },
  { id: 'segundosDeshacer', grupo: 'hoy', clase: CLASE_NUMERO, porDefecto: 10, minimo: 5, maximo: 60, unidad: 'segundos',
    nombre: 'Tiempo para «Deshacer»', descripcion: 'Cuánto tiempo se ve el aviso con el botón «Deshacer» después de marcar o borrar algo.' }
];

// Cuántos días (desde hoy) puede enseñar «Próximas tareas»: los extremos son el mínimo y el máximo del ajuste
// diasProximosHoy y entre ellos van estos. Si el ajuste vale otro número, también sale en el selector.
const DIAS_INTERMEDIOS_PROXIMOS_HOY = [5, 7];
const AJUSTE_DIAS_PROXIMOS_HOY = DEFINICION_AJUSTES.find((ajuste) => ajuste.id === 'diasProximosHoy');
const OPCIONES_DIAS_PROXIMOS_HOY = [AJUSTE_DIAS_PROXIMOS_HOY.minimo, ...DIAS_INTERMEDIOS_PROXIMOS_HOY, AJUSTE_DIAS_PROXIMOS_HOY.maximo];

// Reglas de tipo y evaluable por defecto (DECISIONES.md · Ajustes: paso 5d). Gana la primera que encaja.
const REGLAS_TIPO_POR_DEFECTO = [
  { id: 'test-final', palabras: ['test', 'final'], tipo: 'examen', evaluable: true },
  { id: 'examen', palabras: ['examen'], tipo: 'examen', evaluable: true },
  { id: 'trabajo-evaluable', palabras: ['trabajo', 'evaluable'], tipo: 'entrega', evaluable: true }
];
const CANVAS_EVALUABLE_POR_DEFECTO = true;

// Copia en memoria del documento de ajustes: así los cálculos (que no esperan a la base de datos) leen los
// valores al momento. Se refresca cada vez que se leen los ajustes y al pintar la página.
let ajustesEnMemoria = { id: ID_AJUSTES };

// Recibe el id de un ajuste y devuelve su definición (o undefined si no existe).
function definicionAjuste(id) {
  return DEFINICION_AJUSTES.find((definicion) => definicion.id === id);
}

// Recibe la definición de un ajuste y un valor; devuelve true si es un entero dentro de su mínimo y máximo.
// Sirve también para ignorar valores raros que lleguen en una copia manipulada.
function esValorAjusteValido(definicion, valor) {
  return Number.isInteger(valor) && valor >= definicion.minimo && valor <= definicion.maximo;
}

// Recibe el id de un ajuste y devuelve su valor: el guardado si es válido o, si no, el de por defecto.
function valorAjuste(id) {
  const definicion = definicionAjuste(id);
  const guardado = (ajustesEnMemoria.valores || {})[id];
  return esValorAjusteValido(definicion, guardado) ? guardado : definicion.porDefecto;
}

// Recibe el id de un ajuste de día de revisión y hoy; devuelve true si hoy es ese día.
function esDiaDeRevision(idAjuste, hoy) {
  return diaDeLaSemana(hoy) === valorAjuste(idAjuste);
}

// Recibe el id de un ajuste de día de revisión; devuelve el nombre del día («domingo»).
function nombreDiaDeRevision(idAjuste) {
  return DIAS_SEMANA[valorAjuste(idAjuste)];
}

// Recibe una lista de reglas (guardada o de una copia) y devuelve solo las bien formadas.
function limpiarReglasTipo(reglas) {
  if (!Array.isArray(reglas)) return null;
  return reglas.filter((regla) => regla && Array.isArray(regla.palabras) && regla.palabras.length > 0
    && regla.palabras.every((palabra) => typeof palabra === 'string' && palabra.trim())
    && TIPOS_TAREA.some((tipo) => tipo.id === regla.tipo) && typeof regla.evaluable === 'boolean');
}

// Devuelve las reglas de tipo y evaluable que se usan ahora (las guardadas o, si no hay, las de por defecto).
function reglasTipoActuales() {
  return limpiarReglasTipo(ajustesEnMemoria.reglasTipo) || REGLAS_TIPO_POR_DEFECTO;
}

// Devuelve si todo lo que llega de Canvas es evaluable (casilla de Ajustes).
function canvasEsEvaluable() {
  const guardado = ajustesEnMemoria.canvasEvaluable;
  return typeof guardado === 'boolean' ? guardado : CANVAS_EVALUABLE_POR_DEFECTO;
}

// Recibe el documento de ajustes (o nada) y lo deja como copia en memoria.
function actualizarAjustesEnMemoria(documento) {
  ajustesEnMemoria = documento || { id: ID_AJUSTES };
}

// Recibe la lista de documentos de la colección de ajustes; devuelve el de ajustes sin los campos a null
// (null = «no está», ver quitarNulos) o uno vacío si aún no existe.
function documentoDeAjustes(documentos) {
  const documento = (documentos || []).find((ajustes) => ajustes && ajustes.id === ID_AJUSTES);
  return { ...quitarNulos(documento), id: ID_AJUSTES };
}

// Devuelve el documento de ajustes (vacío si aún no existe) y refresca la copia en memoria.
async function leerAjustes() {
  const ajustes = documentoDeAjustes([await store.get(COLECCION_AJUSTES, ID_AJUSTES)]);
  actualizarAjustesEnMemoria(ajustes);
  return ajustes;
}

// Recibe un objeto con los ajustes que cambian y guarda SOLO esos campos (undefined o null = quitarlo).
// No reescribe el documento entero: así un formulario pintado con valores viejos, dos guardados seguidos u
// otro dispositivo no pueden borrar un campo que no es suyo (REGISTRO_INCIDENCIAS.md · I-07 y M-03).
async function guardarAjuste(cambios) {
  await store.update(COLECCION_AJUSTES, ID_AJUSTES, cambios);
  await leerAjustes();
}

// Recibe { idAjuste: valor } con valores ya validados y los guarda. Solo se guardan los que no son el de
// por defecto: así, si un día cambia un valor por defecto, se aplica a quien no lo había tocado.
async function guardarValoresAjustes(cambios) {
  const valores = { ...((await leerAjustes()).valores || {}) };
  for (const [id, valor] of Object.entries(cambios)) {
    if (valor === definicionAjuste(id).porDefecto) delete valores[id];
    else valores[id] = valor;
  }
  await guardarAjuste({ valores });
}

// Recibe los valores de un grupo { idAjuste: valor } y devuelve los errores [{ id, mensaje }] (vacío si están bien).
// Además de mínimo y máximo, «Examen cerca» no puede pasar de «Exámenes».
function validarValoresAjustes(valores) {
  const errores = [];
  for (const [id, valor] of Object.entries(valores)) {
    const definicion = definicionAjuste(id);
    if (!esValorAjusteValido(definicion, valor)) errores.push({ id, mensaje: `Tiene que estar entre ${describirValorAjuste(definicion, definicion.minimo)} y ${describirValorAjuste(definicion, definicion.maximo)}.` });
  }
  const cerca = valores.diasExamenCerca ?? valorAjuste('diasExamenCerca');
  const examenes = valores.diasExamenes ?? valorAjuste('diasExamenes');
  if (!errores.length && cerca > examenes) errores.push({ id: 'diasExamenCerca', mensaje: `No puede ser más que «Exámenes» (${examenes} días).` });
  return errores;
}

// Recibe la definición de un ajuste y un valor; devuelve cómo se lee («7 días», «5,0», «domingo», «80 %»).
function describirValorAjuste(definicion, valor) {
  if (definicion.clase === CLASE_NOTA) return formatearNota(valor);
  if (definicion.clase === CLASE_DIA) return DIAS_SEMANA[valor];
  if (definicion.unidad === '%') return `${valor} %`;
  // «1 día», «1 semana», «1 segundo»: en singular quitando la «s» final de la unidad
  return `${valor} ${valor === 1 ? definicion.unidad.replace(/s$/, '') : definicion.unidad}`;
}

// Recibe nombres de campos del documento de ajustes y los quita: así vuelven a su valor por defecto.
async function quitarCamposDeAjustes(campos) {
  await guardarAjuste(Object.fromEntries(campos.map((campo) => [campo, null])));
}

// Vuelve a los valores y reglas por defecto (los enlaces y las fechas de copia y lectura no se tocan).
async function restaurarTodosLosAjustes() {
  await quitarCamposDeAjustes(['valores', 'reglasTipo', 'canvasEvaluable']);
}

// Vuelve a las reglas de tipo y evaluable por defecto (y a «Todo lo de Canvas es evaluable»).
async function restaurarReglasTipo() {
  await quitarCamposDeAjustes(['reglasTipo', 'canvasEvaluable']);
}

/* ----- Enlaces ----- */

// Recibe un texto y devuelve la dirección normalizada si es http/https, o null si no vale.
// Se rechaza todo lo demás (por ejemplo «javascript:») por si llega una copia manipulada.
function validarURL(texto) {
  try {
    const direccion = new URL(String(texto).trim());
    const esWeb = direccion.protocol === 'https:' || direccion.protocol === 'http:';
    return esWeb ? direccion.href : null;
  } catch {
    return null;
  }
}

// Recibe un campo de formulario y dice si el usuario lo ha cambiado desde que se pintó (defaultValue = lo pintado).
function campoCambiado(campo) {
  return campo.value.trim() !== campo.defaultValue.trim();
}

// Recibe el formulario de enlaces; si todos son válidos los guarda, si no marca el primero erróneo.
// Solo guarda los campos que has cambiado: si el formulario se pintó con valores viejos (o otro dispositivo
// cambió algo mientras), lo que no tocaste no se pisa (REGISTRO_INCIDENCIAS.md · I-07).
async function guardarEnlaces(formulario) {
  const enlacesCambiados = {};
  let primerCampoErroneo = null;
  for (const enlace of ENLACES) {
    const campo = formulario.elements[enlace.id];
    const valor = campo.value.trim();
    const direccion = valor ? validarURL(valor) : '';  // '' = campo vacío, se quita el enlace
    const esErroneo = direccion === null;
    campo.setAttribute('aria-invalid', String(esErroneo));
    if (esErroneo) primerCampoErroneo = primerCampoErroneo || campo;
    else if (campoCambiado(campo)) enlacesCambiados[enlace.id] = direccion;
  }
  if (primerCampoErroneo) {
    primerCampoErroneo.focus();
    mostrarNotificacion('Revisa la dirección marcada: debe empezar por https:// o http://.');
    return;
  }
  const cambios = {};
  if (Object.keys(enlacesCambiados).length > 0) {
    const enlaces = { ...((await leerAjustes()).enlaces || {}) };
    for (const [id, direccion] of Object.entries(enlacesCambiados)) {
      if (direccion) enlaces[id] = direccion; else delete enlaces[id];
    }
    cambios.enlaces = enlaces;
  }
  for (const nombre of ['nombreExcel', 'nombreAlumnoExcel', 'calendarioCanvas', 'carpetaAula']) {
    const campo = formulario.elements[nombre];
    if (campoCambiado(campo)) cambios[nombre] = campo.value.trim();
  }
  if (Object.keys(cambios).length > 0) await guardarAjuste(cambios);
  mostrarNotificacion('Enlaces guardados.');
}

/* ----- Notas en décimas (la clase de ajuste «nota» y las notas de Estudios) ----- */

// Recibe lo escrito en el campo de nota y devuelve las décimas (0 a 100), o null si no vale.
// Acepta «7», «7,5» y «7.5» (una sola cifra decimal).
function leerNota(texto) {
  const limpio = String(texto).trim().replace(',', '.');
  if (!/^\d{1,2}(\.\d)?$/.test(limpio)) return null;
  const [enteros, decimal = '0'] = limpio.split('.');
  const decimas = Number(enteros) * DECIMAS_POR_PUNTO + Number(decimal);  // Sin números con decimales
  return decimas <= NOTA_MAXIMA_DECIMAS ? decimas : null;
}

// Recibe décimas y devuelve la nota en formato español: 75 → «7,5»; 80 → «8,0».
function formatearNota(decimas) {
  return `${Math.floor(decimas / DECIMAS_POR_PUNTO)},${decimas % DECIMAS_POR_PUNTO}`;
}
