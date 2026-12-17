# Sección Estudios

Las tareas de clase (propias, del Excel de la Agenda, de las prácticas y de Canvas), las asignaturas, las notas,
«Cumplir a tiempo», las novedades de las carpetas del aula y el estado de cada fuente. Es la sección más grande.

Las reglas comunes a todas las secciones están en `src/nucleo/CONTRATO.md`. Nunca escribe en el Excel ni en
Canvas: solo los lee.

## Ficheros

JavaScript (`js/`):

- `26-estudios.js`: reglas sobre los datos, sin interfaz: asignaturas, notas, planes de repaso, «Cumplir a
  tiempo» y resúmenes. Al final, la conversión de copias antiguas de la versión 2 a la 3 (notas en décimas).
- `27-pagina-estudios.js`: la página (`vistaEstudios`), su resumen para Hoy y el registro de la sección.
- `29-sincronizacion.js`: compara lo que han leído las fuentes (filas del Excel o eventos de Canvas) con las
  tareas del panel. Es la misma lógica con datos pegados a mano o leídos por el conector.
- `30-pagina-estudios-fuentes.js`: Estado de las fuentes, la línea de estado y «Sincronizar ahora».
- `31-pagina-ajustes-reglas.js`: las reglas de tipo y evaluable, en Ajustes.
- `34-pagina-ajustes-asignaturas.js`: las asignaturas, en Ajustes.
- `36-practicas.js`: las prácticas del Excel (solo la fila del alumno), con sus estados y las pendientes de
  apuntar en la Agenda.
- `39-carpetas.js`: las novedades en las carpetas del aula. Solo mira nombre, ruta y fecha; nunca abre archivos.
- `39b-carpetas-pendientes.js`: los archivos por revisar de las carpetas del aula (I-19): un archivo nuevo se queda
  pendiente hasta que se le hace el check.
- `39c-carpetas-interfaz.js`: lo que se pinta de las carpetas del aula (M-07): las tarjetas «Por revisar» y
  «Novedades en las carpetas» (con sus categorías, sus grupos por carpeta y cada fila con su «Detalles»), el
  buscador de las dos (filtra en la página; enganche `alPintar` para repintados y `alAbrirTarjeta` al abrir una
  tarjeta), el olvido de los grupos y «Detalles» que se cierran (enganche `alCerrarDesplegables`), las parejas («Posible movimiento
  de…», «Copia en…», calculadas al pintar con la foto), el aviso
  de Hoy, el check y «Marcar los N como revisados». Los datos se quedan en
  `39-carpetas.js` y `39b-carpetas-pendientes.js`.
- `42-canvas-fantasmas.js`: limpia las tareas «fantasma» de Canvas (eventos del propio panel que se leyeron como
  entregas).
- `43-union-canvas.js`: une una tarea del Excel con su entrega de Canvas (misma asignatura, misma fecha y título
  equivalente, siempre las tres) para ver una sola.
- `44-mover-alias.js`: «Moverlo de A a B», para un nombre del Excel o de Canvas guardado en la asignatura
  equivocada.

Los lectores de las fuentes (`src/js/28-lectores-fuentes.js`) son del núcleo: son la capa `Fuentes`.

CSS (`estilos/`). El número decide dónde se une, y en el CSS el orden importa:

- `06b-estudios-descartadas.css`: la tarjeta «Descartadas». Va justo después de `06-lista-tareas.css` (núcleo),
  donde estaba, para que el orden no cambie.
- `21-estudios.css`: el aspecto de Estudios.
- `23-estudios-ajustes.css`: reglas de tipo y asignaturas en Ajustes. Eran el final de `22-ajustes.css`
  (núcleo); el 23 las deja justo después.
- `98-estudios-movil.css`: la línea de estado de las fuentes en el móvil (texto corto). Va después del CSS normal
  de todas las secciones y antes de `99-movil.css`.

## Subpestañas (Etapa 7d)

`vistaEstudios` (en `js/27-pagina-estudios.js`) se reparte en cinco subpestañas, ruta `#estudios/<subpestana>`; `#estudios` abre la recordada o `semana`. No tiene vista de detalle.
- `semana`: «Pendientes de apuntar» (solo si hay), próximos y exámenes · `tareas`: tareas, hechas, descartadas y «Añadir a Estudios».
- `asignaturas`: asignaturas y notas · `progreso`: «Cumplir a tiempo» y «Entregas por semana».
- `fuentes`: estado de las fuentes, «¿Es la misma tarea?», cambios, «Por revisar» y «Novedades».
- Siempre arriba, en las cinco: la línea de estado de las fuentes y el aviso «Solo X · Quitar filtro». El filtro de asignatura vive en `estadoEstudios` y se mantiene al cambiar de subpestaña.
- Saltos (`irASubpestana`): `ir-a-fuentes` y el aviso de lectura sin conector llevan a `fuentes` (focos `titulo-fuentes` / `pegar-excel`); «Archivos por revisar» de Hoy enlaza a `#estudios/fuentes` y el foco va al título «Por revisar».

## Detalle de las barras (M-09)

Al elegir una barra de «Entregas por semana» o «Cumplir a tiempo» (ratón, toque o teclado) sale el detalle de esa
semana con las tareas que cuenta (`detalleDeEntregas`, `detalleDeCumplir` en `27-pagina-estudios.js`; el cálculo, en
`detalleEntregasDeLaSemana` y `detalleCumplirDeLaSemana` de `26-estudios.js`; el dibujo, en el núcleo).

Reglas de las gráficas (I-18, 17 nov):
- Una hecha sin `fechaHecha` no cuenta en «Cumplir a tiempo» (`estadoCumplimiento` da `null`); el detalle la enseña aparte
  (`sinFechaDeHecha`) y la fila de la lista no dice «a tiempo» ni «con retraso».
- «Entregas por semana» cuenta Tarea, Entrega y Examen con fecha (`cuentaEnEntregas`, con `TIPOS_EN_ENTREGAS`); el Evento
  no. `contarEntregasSinFecha` usa la misma condición de tipo.
- La semana actual de «Cumplir a tiempo» va en suave (`posicionSuave`).
- La cifra grande de «Cumplir a tiempo» y la de Hoy salen de `calcularCumplirDeLasSemanas`: solo las semanas de la gráfica.

Por confirmar (Etapa 4, 17 nov): una entrega o tarea del Excel o de Canvas con la fecha pasada no se marca hecha sola
(`debeCompletarsePorFecha` en `29-sincronizacion.js` se limita a exámenes y eventos). La regla es del núcleo
(`estaPorConfirmar`, `07-tareas.js`) y la pregunta se responde en Hoy. Aquí: no cuenta en «Cumplir a tiempo»
(`estadoCumplimiento` da `null`), no es «vencida» (`estaVencidaSinPorConfirmar`), el detalle de «Cumplir a tiempo» la enseña aparte
(`porConfirmar`) y la fila de la lista lleva el chip naranja «Por confirmar», sin botones.

## Qué registra

```js
registrarSeccion({
  id: 'estudios', titulo: 'Estudios', orden: 2, vista: vistaEstudios,
  paraHoy: { resumen: htmlResumenEstudios },
  calendario: { colecciones: [COLECCION_ASIGNATURAS], tituloDeTarea: …, extrasDeTareas: …, alTerminarEnvio: … },
  ajustes: { bloques: { estudios: … }, enFuentes: … },
  copia: { convertirDesdeVersion: convertirCopiaAntiguaDeEstudios },
  enganches: { prepararDatos: …, ocultarTarea: …, marcasEnResumen: …, alQuitarTarea: …, limpiarAlBorrarTarea: …,
               alRestaurarAjustes: …, sincronizar: … }
});
```

- `paraHoy.resumen`: su tarjeta en «Resúmenes» de Hoy.
- `calendario`:
  - `tituloDeTarea`: el título de una tarea en el calendario «Panel de tareas» es «Asignatura: asunto»
    (`tituloDeTareaConAsignatura`).
  - `extrasDeTareas`: marca las tareas del Excel que tienen su entrega en Canvas (`parejasEnCanvasParaElCalendario`).
  - `alTerminarEnvio`: después de cada envío, apunta las tareas fantasma de Canvas
    (`apuntarFantasmasTrasElCalendario`).
- `ajustes`:
  - `bloques.estudios`: las asignaturas y las reglas de tipo, en el grupo Estudios de Ajustes.
  - `enFuentes`: el estado de las prácticas, en el formulario de Fuentes.
- `copia.convertirDesdeVersion`: el paso de la versión 2 a la 3 de una copia antigua (notas de «7,5» a 75
  décimas). El núcleo la llama una vez por versión; solo hace algo con la 2.
- `enganches`:
  - `prepararDatos` y `ocultarTarea`: las tareas de Canvas unidas a una del Excel no salen en las listas, el
    cajón, el contador ni el foco (`apartarUnidas`, `estaUnidaAlExcel`).
  - `marcasEnResumen`: en el resumen .md de la copia, la del Excel con pareja en Canvas lleva «También en Canvas»,
    como en la lista (`marcasDeEstudiosEnResumen`).
  - `alQuitarTarea`: cierra la edición si se borra o descarta la tarea que se estaba editando.
  - `limpiarAlBorrarTarea`: quita la nota de una tarea que se borra (`quitarNotaDeTareaBorrada`).
  - `alRestaurarAjustes`: «Restaurar todo» en Ajustes olvida el borrador de las reglas.
  - `sincronizar`: el botón «Sincronizar ahora» de la cabecera (`sincronizarDesdeCabecera`).

## Datos

Ver `docs/MODELO_DATOS.md`.

- Colecciones: `asignaturas` y `notas` (constantes en `26-estudios.js`), `cambiosFuentes` (en
  `29-sincronizacion.js`), `snapshotCarpetas` y `novedadesCarpetas` (en `39-carpetas.js`) y `pendientesCarpetas` (en
  `39b-carpetas-pendientes.js`).
- Las tareas de Estudios son tareas normales (`tasks`, del núcleo) con la categoría Estudios y su origen (Mía,
  Excel o Canvas).
- Ajustes del grupo Estudios: `diasProximosEstudios`, `diasExamenes`, `diasExamenCerca`, `notaAprobado` y
  `semanasCumplirATiempo`; y `diasFuenteDesactualizada` («Aviso de fuente sin leer»). Además guarda en los
  ajustes lo de cada lectura: momentos, avisos e ids (por ejemplo `excelGuardadoEl`, `avisoCanvas`,
  `ultimaLecturaPracticas`; las constantes `AJUSTE_…` de sus ficheros).

## Qué usa del núcleo

- La capa `Fuentes` (`src/js/04-fuentes.js`, `04b-fuentes-claude.js`, `28-lectores-fuentes.js`): leer el Excel,
  las prácticas, Canvas y las carpetas, y listar una carpeta para comprobar lo que falta antes de darlo por
  eliminado (`comprobarEnCarpeta`, I-22).
- La gráfica semanal (`htmlGraficaBarras` y `htmlGraficaApilada`, en `13-paginas.js`); sus barras están en
  `04-comun.css`.
- `ZONA_HORARIA_MADRID` (`src/js/02-fechas.js`), para enseñar en la hora de Madrid la hora de guardado del
  Excel y las fechas de las carpetas (`formatearMomentoEnMadrid`).
- Piezas de CSS que comparte y por eso están en el núcleo:
  - en `04-comun.css`: Próximos días (con Hoy); las listas de movimientos y de categorías con sus barras,
    `.importe`, `.cifra-resumen` y `.editar-tarea` (con Hogar); `.barra-avance`, `.hecho-texto` y
    `.cifra-resumen-texto` (con Proyectos);
  - en `22-estado-fuentes.css`: las filas de Estado de las fuentes (`.fuente`), porque la del calendario la
    pinta el núcleo.

### Dos maneras de decir «hace cuánto»

Hay dos funciones, y las dos son del núcleo. No es una repetición: cuentan cosas distintas.

- `describirHaceCuanto(dias)` (`src/js/12-cabecera.js`) recibe **días** y devuelve «nunca», «hoy», «ayer» o
  «hace N días». Basta cuando lo que importa es el día:
  - la última copia de seguridad (cabecera);
  - la línea de estado de las fuentes (`describirEstadoFuente`): «Excel: hace 3 días» y, en el móvil, «Excel 3 d»;
  - la última actividad de un proyecto (Proyectos).
- `describirMomentoRelativo(momento)` (`src/js/02-fechas.js`) recibe un **momento con hora** y devuelve
  «hoy a las 10:42 (hace 3 h)», «ayer a las 22:15» o «hace 4 días», en la hora de Madrid. Hace falta porque las
  fuentes se leen varias veces al día:
  - las filas de Estado de las fuentes («Leído hoy a las 10:42 (hace 3 h)», con `htmlUltimaLectura`);
  - las prácticas, las carpetas y el calendario.
  - Con `htmlMomentoRelativo` (`05-utilidades-interfaz.js`), el «hace N min» se actualiza solo mientras la
    página está abierta.

Si algo nuevo necesita decir «hace cuánto»: días → la primera; hora → la segunda. No hace falta una tercera.

## «Hechas» (Etapa 7a)

Tarjeta propia, plegada por defecto, con el selector «Por asignatura / Por fecha» (`htmlBloqueHechasEstudios` en
`27-pagina-estudios.js`; reglas de orden en `26-estudios.js`: `ordenarHechasPorFecha`, `agruparHechasPorAsignatura`).
El orden elegido se guarda en este dispositivo con las dos funciones del núcleo `leerPreferenciaDeDispositivo` y
`guardarPreferenciaDeDispositivo`; la sección nunca toca `localStorage`. Prueba: `probar_hechas_tarjeta_propia`.

## Pruebas

`pruebas/prueba_estudios.py`: la más grande. Lógica y página de Estudios, copias (notas en décimas),
sincronización con el Excel y con Canvas, línea y Estado de las fuentes, asignaturas y nombres, prácticas,
tarjetas fantasma y unión con Canvas, carpetas del aula y el lector de prácticas. Los conectores son simulados y
todos los nombres son inventados. Se lanzan todas con `python3 pruebas/prueba_navegador.py`.

- Contadores «⚠ N» (`avisos` de `SUBPESTANAS_ESTUDIOS`): Esta semana (examen cerca + pendientes de apuntar), Tareas (vencidas + por confirmar) y Fuentes (por revisar + parejas); los pinta el núcleo.
