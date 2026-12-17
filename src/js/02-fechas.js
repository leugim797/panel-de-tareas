/* =====================================================================
   FECHAS
   Las fechas se guardan como texto «AAAA-MM-DD» (y los meses como «AAAA-MM»).
   Para sumar días se usa UTC, porque en hora local los cambios de horario
   (días de 23 o 25 horas) descuadrarían las cuentas.
   ===================================================================== */
const DIAS_SEMANA = ['domingo', 'lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado'];
const MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
const DIAS_CORTOS = ['Dom', 'Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb'];
const MESES_CORTOS = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sept', 'oct', 'nov', 'dic'];
const PATRON_FECHA = /^\d{4}-\d{2}-\d{2}$/;  // AAAA-MM-DD
const PATRON_MES = /^\d{4}-\d{2}$/;          // AAAA-MM

// Recibe un número y devuelve texto con dos cifras: 5 → «05».
function conDosCifras(numero) {
  return String(numero).padStart(2, '0');
}

// Recibe un objeto Date y devuelve su fecha local como «AAAA-MM-DD».
function fechaAISO(fecha) {
  return `${fecha.getFullYear()}-${conDosCifras(fecha.getMonth() + 1)}-${conDosCifras(fecha.getDate())}`;
}

// Fecha simulada para las pruebas (null = usar la fecha real del ordenador).
let hoySimulado = null;

// Devuelve la fecha de hoy como «AAAA-MM-DD». Es el ÚNICO sitio donde la lógica pregunta
// por la fecha actual: así las pruebas pueden simular cualquier día con simularHoy().
function obtenerHoy() {
  return hoySimulado || fechaAISO(new Date());
}

// Momento simulado para las pruebas (null = el reloj real). Ver simularMomento.
let momentoSimulado = null;

// Devuelve el momento actual completo (fecha y hora) en formato ISO: sella la copia de seguridad y las lecturas, y
// sirve para decir «hace 3 h». Con el reloj simulado de las pruebas, ese momento.
function obtenerMomentoActual() {
  return momentoSimulado || new Date().toISOString();
}

// Las carpetas del aula y el menú cuentan los días en la hora de Madrid, y la hora de guardado del Excel (que llega
// en UTC) se enseña en la hora de Madrid (formatearMomentoEnMadrid, en Estudios)
const ZONA_HORARIA_MADRID = 'Europe/Madrid';

// Recibe un momento ISO; devuelve su día «AAAA-MM-DD» en la hora de Madrid (o '' si no hay momento).
// Intl.DateTimeFormat con timeZone pasa el momento a esa zona; 'en-CA' escribe la fecha como AAAA-MM-DD.
function diaEnMadrid(momento) {
  if (!momento) return '';
  return new Intl.DateTimeFormat('en-CA', { timeZone: ZONA_HORARIA_MADRID, year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date(momento));
}

// Devuelve hoy en la hora de Madrid «AAAA-MM-DD», aunque el dispositivo esté en otra zona (a las 0:30 en Madrid ya es
// el día siguiente aunque el reloj del dispositivo diga otra cosa). Con la fecha simulada de las pruebas, esa.
function obtenerHoyEnMadrid() {
  return hoySimulado || diaEnMadrid(obtenerMomentoActual());
}

// Recibe una fecha «AAAA-MM-DD» (o null para volver a la real) y hace que el panel crea que hoy es ese día.
// Solo la usan las pruebas automáticas.
function simularHoy(fechaISO) {
  hoySimulado = fechaISO;
  programarRepintado();
}

// Recibe un momento ISO (o null para volver al reloj real) y hace que el panel crea que es ese instante: el reloj
// y el día (el de Madrid). Solo la usan las pruebas automáticas, para «hace 3 h» sin esperar 3 horas.
function simularMomento(momentoISO) {
  momentoSimulado = momentoISO;
  hoySimulado = momentoISO ? diaEnMadrid(momentoISO) : null;
  programarRepintado();
}

/* ----- Cuánto hace de un momento («hoy a las 10:42 (hace 3 h)») ----- */
const MS_POR_MINUTO = 60 * 1000;
const MINUTOS_POR_HORA = 60;
const HORAS_POR_DIA = 24;

// Recibe un momento ISO; devuelve su hora en Madrid «HH:MM» (24 h; con el cambio de hora incluido: Intl lo sabe).
function horaEnMadrid(momento) {
  const partes = Object.fromEntries(new Intl.DateTimeFormat('es-ES', {
    timeZone: ZONA_HORARIA_MADRID, hour: '2-digit', minute: '2-digit', hourCycle: 'h23'
  }).formatToParts(new Date(momento)).map((parte) => [parte.type, parte.value]));
  return `${partes.hour}:${partes.minute}`;
}

// Recibe los milisegundos que han pasado (de hoy, menos de un día); devuelve «hace unos segundos», «hace N min» o
// «hace N h» (redondeado hacia abajo: a las 2 h 59 min aún es «hace 2 h»).
function describirTiempoTranscurrido(milisegundos) {
  const minutos = Math.floor(Math.max(0, milisegundos) / MS_POR_MINUTO);
  if (minutos < 1) return 'hace unos segundos';
  if (minutos < MINUTOS_POR_HORA) return `hace ${minutos} min`;
  // Con el día simulado de las pruebas el reloj puede no cuadrar: «hoy» nunca pasa de 23 h
  return `hace ${Math.min(Math.floor(minutos / MINUTOS_POR_HORA), HORAS_POR_DIA - 1)} h`;
}

// Recibe un momento ISO (o nada) y, si se quiere, el momento actual; devuelve cuánto hace, en la hora de Madrid:
// «hoy a las 10:42 (hace 3 h)», «ayer a las 22:15» o «hace 4 días» (o null si no hay momento o no es válido).
// Es la ÚNICA función que lo dice: la usan todas las filas de Estado de las fuentes. Los días se cuentan como días de
// Madrid (el de la fecha simulada de las pruebas, si la hay): a las 0:30 lo de las 23:50 ya es «ayer».
function describirMomentoRelativo(momento, ahora = obtenerMomentoActual()) {
  if (!momento || Number.isNaN(new Date(momento).getTime())) return null;
  const dias = contarDiasEntre(diaEnMadrid(momento), obtenerHoyEnMadrid());
  // Un momento «del futuro» (otro reloj adelantado o una fecha simulada anterior) se trata como de hoy
  if (dias <= 0) return `hoy a las ${horaEnMadrid(momento)} (${describirTiempoTranscurrido(new Date(ahora) - new Date(momento))})`;
  if (dias === 1) return `ayer a las ${horaEnMadrid(momento)}`;
  return `hace ${dias} días`;
}

// Recibe «AAAA-MM-DD» y devuelve los milisegundos de ese día a las 00:00 UTC.
function milisegundosUTC(fechaISO) {
  const [anio, mes, dia] = fechaISO.split('-').map(Number);
  return Date.UTC(anio, mes - 1, dia);  // En Date los meses van de 0 a 11
}

// Recibe dos fechas «AAAA-MM-DD» y devuelve cuántos días van de la primera a la segunda.
function contarDiasEntre(desde, hasta) {
  return Math.round((milisegundosUTC(hasta) - milisegundosUTC(desde)) / MS_POR_DIA);
}

// Recibe una fecha «AAAA-MM-DD» y un número de días (puede ser negativo); devuelve la nueva fecha.
function sumarDias(fechaISO, dias) {
  const fecha = new Date(milisegundosUTC(fechaISO) + dias * MS_POR_DIA);
  return `${fecha.getUTCFullYear()}-${conDosCifras(fecha.getUTCMonth() + 1)}-${conDosCifras(fecha.getUTCDate())}`;
}

// Recibe un mes «AAAA-MM» y un número de meses; devuelve el nuevo mes «AAAA-MM».
function sumarMesesAMes(mesISO, meses) {
  const [anio, mes] = mesISO.split('-').map(Number);
  // Se cuenta todo en meses desde el año 0 para que cruzar de año salga solo
  const totalMeses = anio * 12 + (mes - 1) + meses;
  return `${Math.floor(totalMeses / 12)}-${conDosCifras((totalMeses % 12) + 1)}`;
}

// Recibe dos fechas (o meses) y devuelve cuántos meses de calendario hay entre ellas.
function contarMesesEntre(desde, hasta) {
  const [anioDesde, mesDesde] = desde.split('-').map(Number);
  const [anioHasta, mesHasta] = hasta.split('-').map(Number);
  return (anioHasta - anioDesde) * 12 + (mesHasta - mesDesde);
}

// Recibe un mes «AAAA-MM» y devuelve cuántos días tiene (28 a 31).
function contarDiasDelMes(mesISO) {
  const [anio, mes] = mesISO.split('-').map(Number);
  // El día 0 de un mes es el último día del mes anterior: Date.UTC(anio, mes, 0)
  // con «mes» contado desde 1 da justo el último día del mes que buscamos.
  return new Date(Date.UTC(anio, mes, 0)).getUTCDate();
}

// Recibe una fecha «AAAA-MM-DD» y un número de meses; devuelve la nueva fecha.
// Si el día no existe en el mes de destino, se queda en el último: 31 ene + 1 mes = 28 feb.
function sumarMesesAFecha(fechaISO, meses) {
  const mesDestino = sumarMesesAMes(fechaISO.slice(0, 7), meses);
  const dia = Math.min(Number(fechaISO.slice(8, 10)), contarDiasDelMes(mesDestino));
  return `${mesDestino}-${conDosCifras(dia)}`;
}

// Recibe un texto y lo devuelve con la primera letra en mayúscula.
function capitalizar(texto) {
  return texto[0].toUpperCase() + texto.slice(1);
}

// Recibe «AAAA-MM-DD» y devuelve el día de la semana como número: 0 = domingo … 6 = sábado.
function diaDeLaSemana(fechaISO) {
  return new Date(milisegundosUTC(fechaISO)).getUTCDay();
}

// Recibe «AAAA-MM-DD» y devuelve su posición en una semana que empieza en lunes: 0 = lunes … 6 = domingo.
function posicionEnSemana(fechaISO) {
  // getUTCDay da 0 al domingo; sumando 6 y quedándonos con el resto entre 7, el lunes pasa a ser 0
  return (diaDeLaSemana(fechaISO) + 6) % DIAS_POR_SEMANA;
}

// Recibe una fecha y devuelve las 7 fechas de su semana, de lunes a domingo.
function calcularSemana(fechaISO) {
  const lunes = sumarDias(fechaISO, -posicionEnSemana(fechaISO));
  return Array.from({ length: DIAS_POR_SEMANA }, (_, indice) => sumarDias(lunes, indice));
}

// Recibe un mes «AAAA-MM» y devuelve sus semanas para el calendario: una lista de semanas,
// Recibe una semana (7 fechas de lunes a domingo) y un día de la semana como diaDeLaSemana() (0 = domingo … 6 = sábado);
// devuelve la fecha de ese día dentro de la semana. Sirve para los días de revisión de Ajustes.
function fechaDelDiaEnSemana(semana, dia) {
  return semana[(dia + DIAS_POR_SEMANA - 1) % DIAS_POR_SEMANA];
}

// cada una con 7 huecos (lunes a domingo) que tienen una fecha o null si son de otro mes.
function calcularSemanasDelMes(mesISO) {
  const primerDia = `${mesISO}-01`;
  const huecosAntes = posicionEnSemana(primerDia);
  const huecos = Array(huecosAntes).fill(null);
  for (let dia = 1; dia <= contarDiasDelMes(mesISO); dia++) huecos.push(`${mesISO}-${conDosCifras(dia)}`);
  while (huecos.length % DIAS_POR_SEMANA !== 0) huecos.push(null);
  const semanas = [];
  for (let inicio = 0; inicio < huecos.length; inicio += DIAS_POR_SEMANA) {
    semanas.push(huecos.slice(inicio, inicio + DIAS_POR_SEMANA));
  }
  return semanas;
}

// Recibe «AAAA-MM-DD» y devuelve un texto corto como «Lun 2 nov».
function formatearFechaCorta(fechaISO) {
  const fecha = new Date(milisegundosUTC(fechaISO));
  return `${DIAS_CORTOS[fecha.getUTCDay()]} ${fecha.getUTCDate()} ${MESES_CORTOS[fecha.getUTCMonth()]}`;
}

// Recibe «AAAA-MM-DD» y devuelve un texto como «2 nov» (sin el día de la semana).
function formatearDiaYMes(fechaISO) {
  const fecha = new Date(milisegundosUTC(fechaISO));
  return `${fecha.getUTCDate()} ${MESES_CORTOS[fecha.getUTCMonth()]}`;
}

// Recibe «AAAA-MM-DD» y devuelve un texto como «Domingo 1 de noviembre».
function formatearFechaLarga(fechaISO) {
  const fecha = new Date(milisegundosUTC(fechaISO));
  return `${capitalizar(DIAS_SEMANA[fecha.getUTCDay()])} ${fecha.getUTCDate()} de ${MESES[fecha.getUTCMonth()]}`;
}

// Recibe un mes «AAAA-MM» y devuelve un texto como «Noviembre 2026».
function formatearMes(mesISO) {
  const [anio, mes] = mesISO.split('-').map(Number);
  return `${capitalizar(MESES[mes - 1])} ${anio}`;
}

/* ----- Fechas que usan varias secciones (Hoy, Hogar, Proyectos, Estudios) ----- */

// Devuelve el mes de hoy («AAAA-MM»).
function obtenerMesActual() {
  return obtenerHoy().slice(0, 7);
}

// Recibe los días que faltan (negativo = ya pasó) y devuelve «hoy», «en 1 día», «en 5 días» o «vencida hace 2 días».
function describirCuentaAtras(diasQueFaltan) {
  if (diasQueFaltan === 0) return 'hoy';
  if (diasQueFaltan > 0) return diasQueFaltan === 1 ? 'en 1 día' : `en ${diasQueFaltan} días`;
  const pasados = -diasQueFaltan;
  return `vencida hace ${pasados} ${pasados === 1 ? 'día' : 'días'}`;
}

// Recibe el lunes de una semana y devuelve su etiqueta corta: «26 oct».
function etiquetaSemana(lunes) {
  return `${Number(lunes.slice(8, 10))} ${MESES_CORTOS[Number(lunes.slice(5, 7)) - 1]}`;
}

// Recibe el lunes de una semana y devuelve de qué día a qué día va: «9 al 15 nov» o, si cambia de mes, «27 oct al 2 nov».
function etiquetaRangoSemana(lunes) {
  const domingo = sumarDias(lunes, DIAS_POR_SEMANA - 1);
  const mismoMes = lunes.slice(5, 7) === domingo.slice(5, 7);
  return `${mismoMes ? Number(lunes.slice(8, 10)) : etiquetaSemana(lunes)} al ${etiquetaSemana(domingo)}`;
}

