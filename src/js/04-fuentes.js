/* =====================================================================
   FUENTES EXTERNAS: interfaz Fuentes (Excel y Canvas, siempre solo lectura)
   fuentes.estado()                    → qué fuentes se leen solas y cuáles a mano
   fuentes.leerExcel(entrada)          → { ok, motivo?, filas: [{ asignatura, titulo, fecha }] }
   fuentes.leerCanvas(entrada)         → { ok, motivo?, elementos: [{ idFuente, curso, titulo, fecha }] }
   fuentes.leerPracticas()             → { ok, motivo?, practicas: [{ asignatura, codigo, titulo, fecha, texto, hecha, corregida }] } (solo tu fila)
   fuentes.leerCarpetas({ desde })     → { ok, motivo?, completa?, sinRuta?, faltanArchivos?, aviso?, ubicacion?, archivos: [{ id, nombre, ruta, modificado }] }
                                         (carpetas del aula; desde = momento ISO para leer solo lo cambiado después,
                                         null = todo; faltanArchivos = la búsqueda dijo que había más de los que llegaron;
                                         ubicacion = { unidad, raiz }: dónde está la carpeta del aula, para listarla)
   fuentes.comprobarEnCarpeta({ ubicacion, carpeta, ids }) → { ok, motivo?, codigo?, existe?, presentes: [ids], elementos? } (I-22: lista UNA
                                         carpeta, sin buscar ni abrir nada, y dice cuáles de esos ids están dentro;
                                         existe false = la carpeta ya no está)
   fuentes.enviarACalendario({ deseados, tareasLeidas, hoy }) → Etapa 6d (ver 40-calendario.js)
   fuentes.borrarDelCalendario({ marca, fecha }) → { ok, motivo?, borrados } (M-08: borra de «Panel de tareas» solo
                                         el evento con esa marca exacta, buscándolo alrededor de esa fecha)
   Hoy se usa el adaptador manual: «entrada» es lo que pega o sube el usuario
   ({ texto }). En la Etapa 6 se enchufa el de claude.ai, que leerá solo e
   ignorará «entrada»; el resto del panel no cambia.
   Ningún adaptador escribe nunca en el Excel ni en Canvas.
   ===================================================================== */
const MOTIVO_SIN_CONECTOR = 'Sin conector: solo se lee dentro de claude.ai.';
const MOTIVO_SIN_TEXTO = 'No hay nada que leer: pega las filas o elige el fichero.';
const MOTIVO_CALENDARIO_SOLO_CON_CONECTOR = 'Solo funciona dentro de claude.ai, con el conector de Google Calendar.';

const fuentesManuales = {
  async estado() {
    return {
      excel: { disponible: false, manual: true, motivo: MOTIVO_SIN_CONECTOR },
      canvas: { disponible: false, manual: true, motivo: MOTIVO_SIN_CONECTOR },
      carpetas: { disponible: false, manual: false, motivo: MOTIVO_SIN_CONECTOR },
      calendario: { disponible: false, manual: false, motivo: MOTIVO_CALENDARIO_SOLO_CON_CONECTOR }
    };
  },
  // Recibe { texto }: las filas copiadas de la hoja Agenda (o un .csv)
  async leerExcel(entrada = {}) {
    if (!entrada.texto || !entrada.texto.trim()) return { ok: false, motivo: MOTIVO_SIN_TEXTO, filas: [] };
    return { ok: true, filas: interpretarFilasAgenda(separarCeldasPegadas(entrada.texto)) };
  },
  // Recibe { texto }: el contenido del fichero .ics del calendario de Canvas
  async leerCanvas(entrada = {}) {
    if (!entrada.texto || !entrada.texto.trim()) return { ok: false, motivo: MOTIVO_SIN_TEXTO, elementos: [] };
    return { ok: true, elementos: leerCalendarioICS(entrada.texto) };
  },
  // Las hojas de prácticas solo se leen con el conector (no hay lectura a mano)
  async leerPracticas() { return { ok: false, motivo: MOTIVO_SIN_CONECTOR, practicas: [] }; },
  // Las carpetas del aula tampoco: solo con el conector
  async leerCarpetas() { return { ok: false, motivo: MOTIVO_SIN_CONECTOR, archivos: [] }; },
  async comprobarEnCarpeta() { return { ok: false, motivo: MOTIVO_SIN_CONECTOR, presentes: [] }; },
  async enviarACalendario() { return { ok: false, motivo: MOTIVO_CALENDARIO_SOLO_CON_CONECTOR }; },
  async borrarDelCalendario() { return { ok: false, motivo: MOTIVO_CALENDARIO_SOLO_CON_CONECTOR, borrados: 0 }; }
};

let fuentes = fuentesManuales;   // 04b-fuentes-claude.js lo cambia por unas Fuentes que se pueden reemplazar
