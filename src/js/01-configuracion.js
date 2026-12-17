'use strict';

/* =====================================================================
   CONFIGURACIÓN
   Valores fijos con nombre. Si hay que cambiar alguno, se cambia aquí.
   ===================================================================== */
const NOMBRE_APP = 'panel-tareas';           // Marca las copias de seguridad como nuestras
const VERSION_COPIA = 3;                     // Sube si cambia el formato de la copia (2 = céntimos, 3 = notas en décimas)
const VERSION_COPIA_ANTIGUA = 1;             // Copias sin «version» o de antes de la Etapa 3b
const PREFIJO_CLAVES = 'panel:';             // Prefijo de las claves en localStorage
const PREFIJO_FICHERO_COPIA = 'panel-copia-';
const ID_DATOS_EJEMPLO = 'datos-ejemplo';    // <script type="application/json"> con el ejemplo, incrustado por construir.py
const DURACION_NOTIFICACION_MS = 5000;
// Aviso con el resultado de «Sincronizar ahora»: como mínimo el doble que un aviso normal y, si el texto es largo, el
// tiempo de leerlo (unos 14 caracteres por segundo). Con fallos o avisos naranja no se cierra solo.
const DURACION_MINIMA_RESULTADO_MS = 2 * DURACION_NOTIFICACION_MS;
const MS_POR_CARACTER_AVISO = 70;
const ESPERA_LIBERAR_DESCARGA_MS = 1000;     // Margen para que el navegador empiece la descarga
const MS_POR_DIA = 24 * 60 * 60 * 1000;
// Debe coincidir con el @media del CSS (max-width: 760px)
const CONSULTA_MOVIL = '(max-width: 760px)';
const PAGINA_INICIAL = 'hoy';

// Colecciones del modelo de datos (docs/MODELO_DATOS.md). La copia de seguridad recorre esta lista: una colección
// que no está aquí (como «practicas» en las copias antiguas) se ignora al importar. Las prácticas son tareas.
const COLECCIONES = [
  'tasks', 'notas', 'asignaturas', 'proyectos', 'pasos', 'diario', 'metas',
  'habitos', 'habitosMarcas', 'platos', 'menu', 'compra', 'ingresos', 'gastos',
  'gastosFijosPlantilla', 'ajustes', 'snapshotCarpetas', 'bandeja', 'foco', 'cambiosFuentes', 'novedadesCarpetas',
  'pendientesCarpetas', 'paraHoy'   // paraHoy es opcional: una copia sin ella se restaura igual (queda vacía)
];
const COLECCION_TAREAS = 'tasks';
const COLECCION_BANDEJA = 'bandeja';
const COLECCION_FOCO = 'foco';              // Un documento por día; su id es la fecha
const COLECCION_PARA_HOY = 'paraHoy';       // Un documento por elemento elegido; su id es '<tipo>-<refId>'
const TIPO_PARA_HOY_TAREA = 'tarea';
const TIPO_PARA_HOY_PASO = 'paso';          // Un elemento de una sección (paso de proyecto…): el que lleva casilla propia
const COLECCION_MARCAS_HABITOS = 'habitosMarcas';
const COLECCION_AJUSTES = 'ajustes';
const ID_AJUSTES = 'general';                // Los ajustes son un único documento

// Tareas (docs/MODELO_DATOS.md · tasks)
const CATEGORIAS = [
  { id: 'estudios', nombre: 'Estudios' },
  { id: 'proyectos', nombre: 'Proyectos' },
  { id: 'hogar', nombre: 'Hogar' },
  { id: 'otra', nombre: 'Otra' }      // Tareas sueltas: solo salen en Hoy y en el calendario
];
const CATEGORIA_ESTUDIOS = 'estudios';
// Categoría marcada al abrir el formulario en cada página (en Hoy y Ajustes, la del diseño)
const CATEGORIA_POR_PAGINA = { hoy: 'estudios', estudios: 'estudios', proyectos: 'proyectos', hogar: 'hogar', ajustes: 'estudios' };
const ORIGEN_PROPIA = 'mia';
const TIPO_POR_DEFECTO = 'tarea';
// Tipos de tarea (en Estudios se eligen al añadirla)
const TIPOS_TAREA = [
  { id: 'tarea', nombre: 'Tarea' },
  { id: 'entrega', nombre: 'Entrega' },
  { id: 'examen', nombre: 'Examen' },
  { id: 'evento', nombre: 'Evento' }
];
const TIPO_EXAMEN = 'examen';         // En el calendario se marca distinto (rombo naranja)
// Filtros de la lista de pendientes del cajón
const FILTROS_PENDIENTES = [
  { id: 'todas', nombre: 'Todas' },
  { id: 'con-fecha', nombre: 'Con fecha' },
  { id: 'sin-fecha', nombre: 'Sin fecha' }
];
const FILTRO_INICIAL = 'todas';
// Cabecera del calendario, de lunes a domingo
const LETRAS_DIAS_SEMANA = ['L', 'M', 'X', 'J', 'V', 'S', 'D'];
const NOMBRES_DIAS_SEMANA = ['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo'];
const FECHA_SIN_FECHA = '9999-12-31';  // Para ordenar: las tareas sin fecha van detrás de todas

// Repeticiones: { cada: N, unidad }. Los nombres sirven para el texto «Cada 3 días».
const UNIDADES_REPETICION = {
  dias: { singular: 'día', plural: 'días' },
  semanas: { singular: 'semana', plural: 'semanas' },
  meses: { singular: 'mes', plural: 'meses' }
};
const DIAS_POR_SEMANA = 7;
const REPETICION_MINIMA = 1;
const REPETICION_MAXIMA = 365;
// Opciones rápidas del desplegable «Repetir» (las del diseño de Hogar)
const REPETICIONES_PREDEFINIDAS = [
  { cada: 2, unidad: 'dias' }, { cada: 5, unidad: 'dias' },
  { cada: 1, unidad: 'semanas' }, { cada: 2, unidad: 'semanas' },
  { cada: 1, unidad: 'meses' }, { cada: 3, unidad: 'meses' }
];
const VALOR_NO_REPETIR = 'no';
const VALOR_REPETIR_OTRO = 'otro';

// Página Hoy
const DOMINGO = 0;                          // diaDeLaSemana() devuelve 0 los domingos
// Hábitos decididos (DECISIONES.md). Si no hay hábitos guardados se usan estos; tienen id fijo
// para que al cargar el ejemplo (que trae los mismos) nunca salgan repetidos.
const HABITOS_PREDETERMINADOS = [
  { id: 'agua', nombre: 'Beber agua' },
  { id: 'guitarra', nombre: 'Tocar la guitarra' }
];
// Origen de una nota de la bandeja: se deduce del ancho de la pantalla al guardarla
const ORIGENES_NOTA = { movil: 'Desde el móvil', pc: 'Desde el PC' };
// Medidas de la gráfica semanal (en unidades del dibujo SVG; luego se escala al ancho disponible)
const GRAFICA = { ancho: 350, alto: 170, altoBarras: 110, margenArriba: 22, anchoBarra: 28 };

// Página Hogar
const CATEGORIA_HOGAR = 'hogar';
const COLECCION_PLATOS = 'platos';
const COLECCION_MENU = 'menu';              // Un documento por día con plato; su id es la fecha
const COLECCION_COMPRA = 'compra';
const COMIDAS_DEL_DIA = [
  { id: 'comida', nombre: 'Comida' },
  { id: 'cena', nombre: 'Cena' }
];
const PLATOS_ORIENTATIVOS = 30;             // «unos 30 platos»: orientativo, no es un tope
const POSICION_DOMINGO = DIAS_POR_SEMANA - 1; // En calcularSemana() el domingo es el último
// Valores del desplegable de cada hueco del menú
const VALOR_SIN_PLANEAR = '';
const VALOR_OTRO_PLATO = 'otro';
const VALOR_TEXTO_ACTUAL = 'texto';         // El plato escrito a mano que ya tiene el hueco
const PREFIJO_VALOR_PLATO = 'plato:';       // «plato:<id>» para los platos de «Mis platos»

// Dinero y balance del mes (importes siempre en céntimos enteros)
const COLECCION_INGRESOS = 'ingresos';
const COLECCION_GASTOS = 'gastos';
const COLECCION_PLANTILLAS_FIJOS = 'gastosFijosPlantilla';
const CENTIMOS_POR_EURO = 100;
const CATEGORIAS_GASTO = ['Vivienda', 'Teléfono e internet', 'Educación', 'Cuenta conjunta', 'Suministros', 'Ocio', 'Otros'];
const CATEGORIA_CUENTA_CONJUNTA = 'Cuenta conjunta';   // Un fijo más, «sin seguimiento»
const CATEGORIA_GASTO_POR_DEFECTO = 'Otros';
const TIPO_INGRESO = 'ingreso';
const TIPO_GASTO_VARIABLE = 'variable';
const TIPO_GASTO_FIJO = 'fijo';
const TIPOS_MOVIMIENTO = [
  { id: TIPO_INGRESO, nombre: 'Ingreso' },
  { id: TIPO_GASTO_VARIABLE, nombre: 'Gasto variable' },
  { id: TIPO_GASTO_FIJO, nombre: 'Gasto fijo' }
];
const PORCENTAJE_COMPLETO = 100;
const DIA_MINIMO = 1;
const DIA_MAXIMO = 31;
const ESPACIO_SIN_SALTO = '\u00a0';          // Para que «€» no se quede solo en otra línea

// Enlaces (Aula virtual…): se editan y se abren en Ajustes › Fuentes y copias. Las direcciones viven en ajustes.enlaces, nunca en el código. «etiqueta» y «ayuda» (opcionales)
// son lo que se ve en Ajustes cuando el nombre solo no basta. El id 'repositorio' se queda por los datos ya guardados.
const ENLACES = [
  { id: 'aula', nombre: 'Aula virtual' },
  { id: 'excel', nombre: 'Excel de la clase' },
  {
    id: 'repositorio', nombre: 'Enlace a tus prácticas', etiqueta: 'Enlace a tus prácticas (opcional)',
    ayuda: 'Solo es un acceso directo: el botón «Abrir» de Ajustes lo abre en otra pestaña. Por ejemplo, tu repositorio de GitHub con las prácticas o la carpeta donde las entregas. El panel no lo lee. Vacío = sin enlace.'
  }
];

