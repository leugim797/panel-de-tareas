# Sección Hoy

La página de inicio: qué hay que hacer hoy y en los próximos días, el foco del día, la bandeja de notas rápidas,
los hábitos y la gráfica de tareas hechas. También recoge lo que las demás secciones le dan para Hoy.

Las reglas comunes a todas las secciones están en `src/nucleo/CONTRATO.md`.

## Subpestañas (Etapa 7c)

Hoy usa el componente común `36-subpestanas.js` (`registrarSeccion({ subpestanas: SUBPESTANAS_HOY })`). Rutas: `#hoy` (abre la
última elegida en este dispositivo o, si no hay, «Ahora»), `#hoy/proximas`, `#hoy/semana`.
- **Ahora**: Foco del día, Por confirmar, Para hoy. **Próximas**: Próximas tareas, Bandeja de entrada.
  **Semana**: el tablero semanal, Hábitos, Tareas completadas esta semana y los resúmenes por área.
- El aviso «Hoy es domingo: toca la revisión semanal» sale siempre arriba, antes de los bloques, en las tres.
- `vistaHoy(datos, id, subpestana)` solo reparte los bloques; cada uno conserva su HTML y sus `data-clave-foco`.
- Tarjetas a la medida: cada subpestaña es una `.rejilla.rejilla-hoy` y cada tarjeta pide su ancho en `--w`
  (`estilos/04-hoy.css`); «Para hoy» y «Próximas tareas» crecen para repartir el hueco.
- Las pruebas que miran un bloque abren antes su subpestaña (`abrir_subpestana_hoy`, `location.hash = "#hoy/semana"`).

## Tablero semanal (Hoy › Semana, encargo 3 de la Etapa 7c)

Tarjeta «Semana» arriba de la subpestaña: una columna por día, de lunes a domingo, con las flechas «‹ Semana anterior» y
«Semana siguiente ›» y el rango de fechas. La semana mostrada vive solo en `estadoHoy.desplazamientoSemanas` (no se guarda: al
recargar vuelve a la actual). Cálculo puro: `calcularTableroSemana` (`08-hoy.js`); vista: `htmlBloqueTablero` (`14-pagina-hoy.js`).
- Una **pendiente** sale en la columna de su fecha; una **hecha**, en la del día en que se hizo (`fechaHecha`, como la gráfica).
- Estados: vencida (`.fecha-vencida`, ⚠ y «Vencida», fondo rojo suave), por confirmar (sin acciones, se responde en Ahora),
  pendiente y hecha (verde, tachada y con ✓). Dentro del día, por ese orden y luego por título. Sin tareas: «Nada con fecha».
- Las pendientes con fecha pasada **anterior a la semana mostrada** salen en su **primer día** (lunes); solo en la semana actual
  y las futuras (en una semana ya pasada no se amontonan).
- Acciones de cada pendiente: su casilla (la misma del cajón: `marcarTareaHecha`) y «Para hoy» / «Quitar de hoy» (las acciones
  `copiar-para-hoy` y `quitar-para-hoy` de siempre). Pulsar el título no hace nada.
- Responde por container query al ancho de su propio contenedor (`.contenedor-tablero`): > 840 px, 7 columnas; menos, columnas de
  al menos 220 px; en móvil, una. Al abrir Semana en móvil, el día de hoy se lleva a la vista (`alPintarTablero`).
- La subpestaña Semana pide `cajonCerrado: true`: el cajón se cierra al entrar (sin guardarlo) y Ahora/Próximas lo vuelven a abrir.

## Ficheros

- `js/08-hoy.js`: las reglas sobre los datos, sin interfaz. «Para hoy» (lo elegido, `calcularParaHoy`, y su limpieza), «Próximas tareas» (`calcularProximosDias`: vencidas y los N días) y tareas hechas por día; el
  foco del día; la bandeja de entrada; los hábitos (cada vez que se cumple uno se guarda una marca
  `{ habitoId, fecha }`); `calcularPorConfirmar` (las entregas y tareas del Excel o de Canvas con la fecha pasada,
  ver `estaPorConfirmar` en el núcleo).
- `js/14-pagina-hoy.js`: la página (`vistaHoy`) y sus botones (confirmar o elegir otro foco, marcar un hábito, y
  «Sí, la hice» / «No» de la tarjeta «Por confirmar (N)», que sale bajo el foco solo si N > 0 y con «Deshacer»). Tras responder, el foco va a la siguiente pregunta; si era la última, al título de la página
  (`<h1 data-clave-foco="titulo-hoy">`), porque la tarjeta desaparece. Los días futuros del hábito se ven con texto apagado, no con opacidad (contraste ≥ 4,5:1).
- `estilos/04-hoy.css`: foco, «Por confirmar», hábitos, bandeja de notas y los anchos de las tarjetas. Va justo después de `04-comun.css` (núcleo), adonde
  pasaron en la Etapa 7b las piezas que estaban aquí y comparte con Estudios.
  - `.tarjeta .lista-notas` vive aquí y no en `04-comun.css`: `.lista-notas` solo la pinta Hoy.

## Qué registra

```js
registrarSeccion({ id: 'hoy', titulo: 'Hoy', orden: 1, cajonAbierto: true, vista: vistaHoy });
```

Nada más: Hoy no da nada a las otras secciones. Al revés, ellas le dan lo suyo por `paraHoy` (resúmenes, avisos
y elementos con fecha), y el núcleo lo junta (`resumenesDeSecciones`, `avisosDeSecciones` en `13-paginas.js`).
Es la única sección que abre el cajón al entrar (`cajonAbierto: true`).

## Datos

Ver `docs/MODELO_DATOS.md`.

- Colecciones: `paraHoy` (un documento por tarea o paso elegido: `{ id: '<tipo>-<refId>', tipo, refId, dia }`; `COLECCION_PARA_HOY`, en el núcleo, y opcional en la copia de seguridad), `bandeja`, `foco` (un documento por día; su id es la fecha), `habitos` y `habitosMarcas`. Sus
  constantes (`COLECCION_BANDEJA`, `COLECCION_FOCO`, `COLECCION_MARCAS_HABITOS`) están en el núcleo,
  `src/js/01-configuracion.js`. La de `habitos` no tiene constante: llega con la lista de colecciones de ese fichero.
- Las tareas (`tasks`) son del núcleo (`src/js/07-tareas.js`).
- Ajuste: `diasProximosHoy` (cuántos días después de hoy enseña «Próximas tareas»; también se cambia con el selector del bloque, opciones en `OPCIONES_DIAS_PROXIMOS_HOY`, definida en `src/js/06-ajustes.js`: los extremos salen del mínimo y el máximo del ajuste).
- «Para hoy» usa `htmlFilaTarea` del núcleo con `hecha`, `detalleExtra` y `accionesExtra`; borrar una tarea tuya quita su documento (`35-borrar-y-descartar.js`).

## Qué usa del núcleo

- La lista de tareas, el cajón y su formulario (`src/js/07-tareas.js`, `18-cajon.js`, `19-cajon-formulario.js`).
- La gráfica semanal de barras (`htmlGraficaBarras`, en `13-paginas.js`) y su CSS (`04-comun.css`).
- «Próximas tareas» comparte con el «Próximos días» de Estudios el CSS de `.lista-dias` y `.dia-proximo` (`04-comun.css`); lo propio de Hoy (botones, «Vencidas», «de ayer») está en `estilos/04-hoy.css`.

## Teclado en Semana

Con el foco dentro de la tarjeta «Semana», ← y → pasan a la semana anterior y siguiente (`registrarAtajoPeriodo`, del núcleo; ver
`CONTRATO.md`). No actúan en campos (casillas incluidas) ni en subpestañas. El foco queda en la flecha correspondiente.

## Pruebas

`pruebas/prueba_hoy.py`: la lógica de Hoy, las subpestañas (`probar_subpestanas_hoy`), sus bloques, borrar una nota de la bandeja, «Por confirmar» y «Para hoy» (`probar_para_hoy`, con `simularHoy`). Lo que las demás
secciones ponen en Hoy se prueba en sus propias pruebas (por ejemplo, los pasos de proyecto en Hoy, en
Proyectos). Se lanzan todas con `python3 pruebas/prueba_navegador.py`.

- Contadores «⚠ N»: `avisos` de `SUBPESTANAS_HOY` (Ahora = por confirmar, Próximas = vencidas); los pinta el núcleo (`DECISIONES.md`).
