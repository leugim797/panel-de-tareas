# Sección Proyectos

El tablero de proyectos, la vista de cada proyecto (hoja de ruta con pasos, diario y enlaces), sus `ROADMAP.md`
y `DIARIO.md`, y el seguimiento: inactividad, metas, pasos por semana y revisión semanal.

Las reglas comunes a todas las secciones están en `src/nucleo/CONTRATO.md`.

## Ficheros

- `js/20-proyectos.js`: reglas sobre los datos de proyectos, pasos de la hoja de ruta y diario, sin interfaz.
  También lo que da a Hoy y al calendario (ver «Qué registra»).
- `js/21-pagina-proyectos.js`: la página (`vistaProyectos`), repartida en dos subpestañas (`tablero` = «Nuevo proyecto» + tablero;
  `seguimiento` = metas, pasos completados, revisión semanal y «Publicar en GitHub»; el aviso de inactividad sale arriba en las dos),
  y el registro de la sección (`detalle: true`).
- `js/22-pagina-proyecto.js`: la vista de un proyecto. Su ruta es `#proyectos/<id>`: `vistaProyectos` recibe el
  id y, si lo hay, pinta el proyecto en vez de las subpestañas (sin barra). `#proyectos` abre la subpestaña recordada o `tablero`.
  «Nuevo proyecto» y «Empezar la revisión» (desde Hoy) usan `irASubpestana` con el foco en `proyecto-nombre` / `revision-avanzado`.
- `js/23-markdown-proyecto.js`: genera y lee `ROADMAP.md` y `DIARIO.md`. Se generan siempre a partir de los datos
  (no se guarda una copia aparte); al importar, los pasos se emparejan por su texto.
- `js/24-seguimiento-proyectos.js`: reglas del seguimiento: inactividad, metas, pasos por semana, revisión
  semanal, y editar o borrar entradas del diario.
- `js/25-pagina-proyectos-seguimiento.js`: la parte de la página del seguimiento, el resumen para Hoy y el aviso
  de la revisión semanal.
- `estilos/20-proyectos.css`: el aspecto de Proyectos. `.meta .barra-avance` vive aquí porque `.meta` solo la pinta
  Proyectos.

## Qué registra

```js
registrarSeccion({
  id: 'proyectos', titulo: 'Proyectos', orden: 3, vista: vistaProyectos,
  paraHoy: { resumen: htmlResumenProyectos, avisos: htmlAvisoRevisionEnHoy,
             colecciones: [COLECCION_PASOS, COLECCION_PROYECTOS], elementosConFecha: elementosConFechaDeProyectos },
  calendario: { colecciones: [COLECCION_PASOS, COLECCION_PROYECTOS], eventos: eventosDeCalendarioDeProyectos },
  enganches: { limpiarAlBorrarTarea: quitarVinculoDeProyectos }
});
```

- `paraHoy.resumen` y `paraHoy.avisos`: su tarjeta en «Resúmenes» de Hoy y, el día de la revisión semanal, el
  aviso de que toca la revisión («Hoy es domingo: toca la revisión semanal») arriba de Hoy.
- `paraHoy.elementosConFecha`: los pasos con fecha van con las tareas. Los pendientes de proyectos en curso salen
  en Para hoy, Próximos días, el cajón, el contador y el foco; los hechos cuentan en la gráfica semanal.
- `calendario.eventos`: los pasos que van al calendario «Panel de tareas», con clave `paso:<id>`.
  Además (M-08), al completar un paso con fecha, su evento se borra en cuanto ya no se puede deshacer
  (`borrarPasoDelCalendario`, en `20-proyectos.js`, desde el «clic» de `22-pagina-proyecto.js`), sin
  esperar a «Sincronizar ahora».
- `enganches.limpiarAlBorrarTarea`: si se borra una tarea a la que apuntaba un proyecto, quita ese vínculo
  (y «Deshacer» lo devuelve).

## Datos

Ver `docs/MODELO_DATOS.md`.

- Colecciones: `proyectos`, `pasos` y `diario` (constantes en `20-proyectos.js`) y `metas` (en
  `24-seguimiento-proyectos.js`).
- Ajustes: `diasInactividad` (desde cuántos días sin actividad un proyecto en curso lleva el aviso «¿Pausar o
  retomar?»), `semanasGraficaPasos` (semanas de la gráfica de pasos completados) y `diaRevisionProyectos` (qué día
  toca la revisión semanal).

## Qué usa del núcleo

- «Actualizado hace N días» de cada proyecto, con `describirHaceCuanto` (`src/js/12-cabecera.js`). Ver el
  apartado «Dos maneras de decir hace cuánto» en `src/secciones/estudios/LEEME.md`.
- La gráfica semanal (`htmlGraficaBarras`, `13-paginas.js`); su barra suave (`.grafica-barra.suave`) está en
  `04-comun.css`.
- Piezas de CSS que comparte y por eso están en `04-comun.css`: `.barra-avance`, `.hecho-texto` y
  `.cifra-resumen-texto` (también las usa Estudios), y el aviso «toca hoy» y `.tarjeta-ancha` (también los usa
  Hogar).
- El aspecto de los textarea de los formularios (`.campo textarea`, en `03-formularios.css`), que usa el diario.

## Pruebas

`pruebas/prueba_proyectos.py`: tablero, lógica, `ROADMAP.md` y `DIARIO.md`, vista de un proyecto, pasos en Hoy,
móvil, terminar un proyecto, seguimiento y la copia con los campos de la Etapa 4. Se lanzan todas con
`python3 pruebas/prueba_navegador.py`.

- Contador «⚠ N» en Tablero (`avisos` de `SUBPESTANAS_PROYECTOS`): proyectos En curso parados; Seguimiento no lo lleva.
