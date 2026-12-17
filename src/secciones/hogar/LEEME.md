# Sección Hogar

Las tareas de casa, el menú de la semana, «Mis platos», la lista de la compra y el balance del mes (ingresos,
gastos fijos y variables, y lo disponible para variables).

Las reglas comunes a todas las secciones están en `src/nucleo/CONTRATO.md`.

## Ficheros

- `js/09-hogar.js`: reglas sobre los datos de platos, menú y compra. Un hueco del menú (comida o cena de un día)
  es `null` (sin planear), `{ platoId }` (un plato de «Mis platos») o `{ texto, nuevo }` (escrito a mano).
  Al final, la conversión de copias antiguas de la versión 1 a la 2 (ver «Qué registra»).
- `js/10-dinero-y-balance.js`: leer y enseñar importes, y el balance del mes. Los importes se guardan en
  **céntimos enteros** (1.234,56 € → 123456): con decimales, 0,1 + 0,2 no da exactamente 0,3 en JavaScript.
  Ingresos, gastos y balance cuentan solo lo cobrado y lo pagado; lo previsto se enseña aparte.
- `js/15-pagina-hogar.js`: la página (`vistaHogar`), sus botones y formularios. Se divide en subpestañas
  (`SUBPESTANAS_HOGAR`, ruta `#hogar/<id>`): `tareas` (tareas del hogar), `menu` («Menú y compra»), `platos`
  («Mis platos» y «Platos retirados») y `balance` (balance, gasto por categoría y movimientos). El aviso de revisión
  sale arriba en las cuatro. Los saltos entre partes (`ir-a-movimiento`, `ir-al-balance`, `ir-al-menu`) usan
  `irASubpestana(pagina, subpestana, claveFoco)`: el destino lleva `data-clave-foco`.
  «Borrar para siempre» deja la fila como «Borrado «X» · Deshacer» durante 10 s (`estadoHogar.platosBorrados`,
  un temporizador por fila); al caducar el borrado ya era firme. Ver DECISIONES.md.
- `js/16-pagina-hogar-balance.js`: la parte de la página del balance del mes, y su resumen para Hoy.
- `estilos/05-hogar.css`: el aspecto de Hogar.
- `estilos/98-hogar-movil.css`: el menú en una columna en el móvil. Va con el 98 para unirse después del CSS
  normal de todas las secciones (y así ganar a sus reglas de escritorio) y antes de `99-movil.css`.

## Qué registra

```js
registrarSeccion({
  id: 'hogar', titulo: 'Hogar', orden: 4, vista: vistaHogar, subpestanas: SUBPESTANAS_HOGAR,
  paraHoy: { resumen: htmlResumenHogar, prepararAntesDePintar: … },
  copia: { convertirDesdeVersion: convertirCopiaAntiguaDeHogar },
  enganches: { alQuitarTarea: cerrarEdicionEnHogar }
});
```

- `paraHoy.resumen`: la tarjeta de Hogar en «Resúmenes» de Hoy.
- `paraHoy.prepararAntesDePintar`: la primera vez que se abre un mes, copia sus gastos fijos de las plantillas
  (`asegurarFijosDelMes`), para que el resumen los cuente.
- `copia.convertirDesdeVersion`: el paso de la versión 1 a la 2 de una copia antigua (importes a céntimos, gastos
  fijos con mes y menú por huecos). El núcleo la llama una vez por versión; solo hace algo con la 1.
- `enganches.alQuitarTarea`: si se borra o descarta la tarea que se estaba editando en Hogar, cierra su
  formulario.

## Datos

Ver `docs/MODELO_DATOS.md`.

- Colecciones: `platos`, `menu` (un documento por día; su id es la fecha), `compra`, `ingresos`, `gastos` y
  `gastosFijosPlantilla`. Sus constantes están en el núcleo (`src/js/01-configuracion.js`), no en Hogar.
- Las tareas del hogar son tareas normales (`tasks`, del núcleo) con la categoría Hogar.
- Ajustes: `diaRevisionHogar` (qué día toca repasar el balance) y `umbralGastoVariable` (desde qué porcentaje de
  lo disponible se avisa en naranja). Además, `semanaSinGastosHogar` (`AJUSTE_SEMANA_SIN_GASTOS`): el lunes de la
  semana en que se pulsó «Esta semana no he gastado nada».

## El aviso «Toca hoy»

El día de revisión, arriba de Hogar (`htmlAvisoRevisionHogar`). Pide repasar el balance hasta que hay un gasto variable
con fecha de esta semana (de lunes a domingo) o se pulsa «Esta semana no he gastado nada»
(`balanceDeLaSemanaRepasado`). Los fijos y los ingresos no cuentan. Ese botón se guarda en los ajustes compartidos,
así que vale en todos los dispositivos, ofrece «Deshacer» y dura hasta la semana siguiente. Si quedan platos nuevos
por decidir en el menú, el aviso sigue solo con eso y con «Ir al menú».

## Qué usa del núcleo

- Las tareas y su formulario de edición.
- Piezas de CSS que comparte con otras secciones y que por eso están en `04-comun.css`: las listas de movimientos
  y de categorías con sus barras, `.importe` y `.cifra-resumen` (también las usa Estudios), y el aviso «toca hoy»
  y `.tarjeta-ancha` (también los usa Proyectos).

## Pruebas

`pruebas/prueba_hogar.py`: lógica y página de Hogar (tareas, menú, platos, compra, móvil), formato de importes,
meses y reglas del balance, plantillas de fijos, la conversión de una copia de la versión 1 y el id de los fijos.
Se lanzan todas con `python3 pruebas/prueba_navegador.py`.

- Contador «⚠ N» en Tareas (`avisos` de `SUBPESTANAS_HOGAR`): pendientes del hogar con fecha pasada; las demás partes no lo llevan.
- Atajo ← / →: en el menú pasan de semana y en el balance de mes (`registrarAtajoPeriodo`, del núcleo), con el foco dentro de su tarjeta y fuera de los campos; el foco queda en la flecha usada. Las flechas llevan `aria-keyshortcuts` y `title`.
