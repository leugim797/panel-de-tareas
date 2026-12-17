# Contrato entre el núcleo y las secciones

Desde la Etapa 7b, el panel tiene un **núcleo** y unas **secciones**: Hoy, Estudios, Proyectos y Hogar.
Este documento resume las reglas. El detalle de cada campo está en el comentario de `registrarSeccion`,
en `src/js/13-paginas.js`, que es la referencia.

## La regla

- Una sección **solo usa el núcleo**. Nunca usa nada de otra sección: ni funciones, ni constantes, ni CSS.
- El núcleo **no usa nada de una sección**. Lo que necesita de ellas le llega por el registro.
- Ajustes es del núcleo. Lo que una sección añade a Ajustes también le llega por el registro.

`construir.py` lo comprueba cada vez que genera o comprueba el `index.html`. Si hay algún cruce, **para**
y no genera nada. Para ver la lista: `python3 construir.py --cruces`.

## Qué es un cruce

**En JavaScript**, un fichero usa un nombre definido en otra sección, o el núcleo usa uno de una sección.
No cuentan las propiedades (`datos.nombre`), los comentarios ni las variables locales que se llamen igual.

**En CSS**, una pieza (clase o id) es de quien la pinta en su JavaScript (`class="…"`, `className`,
`classList` o `id="…"`), o del núcleo si está en `pagina.html`. Hay cruce cuando:

- una regla de una sección no está limitada a una pieza suya y alcanza piezas de otro.
  Ejemplo: `.tarjeta > .boton` en el CSS de Hogar daba formato a los botones de todas las páginas.
- una regla del núcleo está limitada a una pieza que pinta una sola sección.
  Ejemplo: `.fila-descartada` en `06-lista-tareas.css`, que solo pinta Estudios.

Una regla como `.tarjeta-asignatura .boton` en el CSS de Estudios **no** es un cruce, porque solo
Estudios pinta `.tarjeta-asignatura`.

Lo que se monta por partes (`estado-${…}`) no se ve, así que no cuenta.

Si dos secciones necesitan la misma pieza, la pieza pasa al núcleo (CSS en `04-comun.css`; JavaScript
en el fichero del núcleo que le toque) y las dos la usan desde allí. Por ejemplo, decir «hace cuánto»: hay dos
funciones del núcleo, `describirHaceCuanto` (días) y `describirMomentoRelativo` (con hora). Cuándo usar cada una
está en `src/secciones/estudios/LEEME.md`, «Dos maneras de decir hace cuánto».

## Cómo se registra una sección

Al final de su fichero de página, cada sección llama a:

```js
registrarSeccion({
  id: 'ocio', titulo: 'Ocio', orden: 5,   // orden = sitio en el menú (1 = la primera)
  cajonAbierto: false,                    // si el cajón está abierto al entrar
  vista: vistaOcio,                       // (datos, id, subpestana) → { cabecera, cuerpo } en HTML
  subpestanas: [{ id: 'a', titulo: 'A' }], // opcional: partes de la página (ver «Subpestañas»); una parte con
                                          // cajonCerrado: true cierra el cajón al entrar (sin guardarlo como preferencia);
                                          // avisos(datos, hoy) → número: el núcleo pinta «⚠ N» en la pestaña
  paraHoy: { … },        // opcional: resumen, avisos y elementos con fecha para Hoy, el cajón y el foco
  calendario: { … },     // opcional: lo que envía al calendario «Panel de tareas»
  ajustes: { … },        // opcional: bloques en un grupo de Ajustes y campos en Fuentes
  copia: { … },          // opcional: convertirDesdeVersion para copias de versiones anteriores
  enganches: { … }       // opcional: avisos del núcleo a los que responde
});
```

De ahí salen el menú, las rutas (`#ocio`) y el título de la pestaña. No hace falta tocar nada más del
núcleo.

**Copias antiguas:** el núcleo llama a `copia.convertirDesdeVersion(colecciones, version)` una vez por
versión (1, 2…), en todas las secciones. Cada sección convierte solo el paso de `version` a `version + 1`
que le toca (Hogar: 1 → 2; Estudios: 2 → 3). Así el orden del menú no importa.

**Desplegables dentro de otros (v30):** al plegar una tarjeta o al cerrarse un `<details>`, el núcleo
cierra los `<details>` de dentro. Si la sección recuerda en memoria cuáles tiene abiertos, los olvida
con el enganche `alCerrarDesplegables(contenedor)`. Al abrir una tarjeta con su flecha, lo de dentro
sale cerrado; con `alAbrirTarjeta(tarjeta)` la sección puede volver a abrir lo que toque.

**Resumen plegable:** el `<summary>` de un `<details>` lleva `class="resumen-plegable"` y, dentro, `ICONO_PLEGAR`
(si quiere flecha). El núcleo da 44 px, sin marcador, flex y la flecha que gira al cerrarse; la sección solo añade
lo suyo (peso, color) en una regla pequeña sobre su `summary`.

**Subpestañas (7c):** una sección que se divide en partes lo declara con `subpestanas: [{ id, titulo }]` en
`registrarSeccion`. El núcleo (`36-subpestanas.js`) pinta la barra (`role="tablist"`, flechas ← → Inicio Fin) y
envuelve el cuerpo en un `role="tabpanel"`. La vista recibe la subpestaña activa como **tercer argumento**,
`vista(datos, id, subpestana)`, y devuelve solo el contenido de esa (la cabecera y las acciones, como siempre).
La ruta es `#pagina/subpestana`; sin ella se abre la última elegida en este dispositivo o la primera
(`panel-dispositivo:subpestana:<pagina>`, fuera del Store y de la copia). Una sección sin `subpestanas` recibe
`null` y funciona como siempre, y su `id` de la ruta sigue siendo suyo (p. ej. un proyecto). Ajustes usa lo mismo
con sus grupos.
Tras cada pintado, `mostrarSubpestanaActiva` centra la pestaña activa asignando solo `scrollLeft` de la barra (nunca `scrollIntoView`).

**Detalle y saltos entre partes (7d):** con `detalle: true` en `registrarSeccion`, un id de ruta que no es una
subpestaña (`#proyectos/<id>`) se pinta como detalle: sin barra ni panel, la vista recibe `(datos, id, null)` y no
se recuerda ninguna parte. Sin la opción, un id desconocido abre la recordada o la primera. Para saltar a un elemento
de otra parte (o de la misma) usa `irASubpestana(pagina, subpestana, claveFoco)` (`36-subpestanas.js`): el elemento
lleva `data-clave-foco`; si está en una tarjeta plegable plegada, se abre antes de enfocarlo. `irA(selector)` sigue
siendo solo para la página pintada.

## Botones, formularios y campos

Cada fichero registra lo suyo al final, y `99-arranque.js` solo escucha los eventos y busca en estos
registros:

- `registrarAcciones({ 'valor-de-data-accion': funcion })`
- `registrarFormularios({ 'id-o-data-formulario': funcion })`
- `registrarCambio('selector', funcion)`
- `registrarEntrada('selector', funcion)`: con cada letra que se escribe en el campo (el evento
  `input`), por ejemplo un buscador que filtra mientras escribes. `registrarCambio` llega al salir
  del campo.
- `registrarTecla('selector', funcion)`: al pulsar una tecla con el foco en un elemento que cumple el
  selector; la función recibe el elemento y el evento, y si atiende la tecla llama a `preventDefault()`.
  Por ejemplo, las flechas entre las columnas de una gráfica con detalle (`13-paginas.js`).
- `data-accion-escape="valor-de-data-accion"` en un campo: con Escape, se hace esa acción registrada
  (por ejemplo, «Ahora no» en la línea del diario del tablero de Proyectos).
- `data-enter-envia` en un `<textarea>`: Intro envía su formulario y Mayús+Intro hace un salto de línea.

Dos funciones del núcleo para lo que pasa después de un aviso (M-08):

- `mostrarNotificacion(texto, accion, { alCerrar })`: `alCerrar` se llama cuando ese aviso se va sin
  pulsar su botón (se acaba su tiempo, se pulsa la × o lo sustituye otro aviso). Si el aviso nuevo
  trae la misma función, es el mismo aviso que vuelve a salir y no se llama.
- `borrarEventoDelCalendarioPanel(tipo, id, fecha)`: borra de «Panel de tareas» solo el evento con la
  marca exacta `panel-tareas:<tipo>:<id>`, por la única puerta de escritura. Sin conector o con otro
  dispositivo sincronizando no hace nada; si falla, solo lo dice en la consola.

## Un ejemplo de lo compartido: «Por confirmar» (Etapa 4)

Hoy pregunta «¿La hiciste?» por tareas que vienen del Excel o de Canvas, y Estudios las enseña con su chip y las
deja fuera de «Cumplir a tiempo». Ninguna usa código de la otra: la regla vive en el núcleo (`07-tareas.js`:
`estaPorConfirmar`, `confirmarTareaHecha`, `responderNoLaHice`, `deshacerNoLaHice`) y las dos la usan desde allí.
Para el nombre de la asignatura, Hoy usa `tituloDeTareaEnCalendario`, que pregunta a las secciones por el registro.

Una preferencia suelta de este dispositivo (p. ej. un orden elegido) se lee y se guarda con `leerPreferenciaDeDispositivo(nombre)` y `guardarPreferenciaDeDispositivo(nombre, valor)` (texto); una sección nunca toca `localStorage`. Lo que forma parte de los datos va al `Store`, no aquí.

## Tema y modo (9c)

`<html>` lleva siempre los dos atributos `data-tema` (moderno, informatico) y `data-modo` (claro, oscuro; el modo Automático se resuelve desde el sistema y se actualiza si este cambia). Los pone `src/js/34-tema-y-modo.js` y se guardan por dispositivo (`panel-dispositivo:tema` y `panel-dispositivo:modo`), fuera del Store y de la copia. Todo color, sombra y radio sale de los tokens de `01-base.css` (`var(--…)`): ni el núcleo ni las secciones escriben colores sueltos, así los dos temas y los dos modos funcionan solos.

## Navegación (7c, encargo 1a)

La navegación es del núcleo (`<header class="cabecera">` en `pagina.html`, `12-cabecera.js`, `02-cabecera.css`, y su parte móvil en
`99-movil.css`). Las secciones no la tocan: solo se registran y de ahí sale su enlace.

- **PC:** barra lateral fija de 208 px (`--ancho-barra-lateral`); el `body` le deja sitio con `padding-left`. Arriba, «Mi panel» y
  `.menu-principal` (un `<a data-pagina>` por sección, con `aria-current="page"` en la activa). Abajo, siempre a la vista
  (`.herramientas`): estado del Excel con «Sincronizar ahora» (`#estado-sync`, `#boton-sincronizar`), «Copia de seguridad»
  (`#menu-copia`, con «Última copia…» en `#texto-copia`) y `#panel-mas` con el enlace «Ajustes» (`#enlace-ajustes`, ruta `#ajustes`)
  y A− / A+ (`#texto-menor`, `#texto-mayor`). `--alto-cabecera-fija` y `--alto-barra-inferior` valen 0.
- **Móvil (≤ 760 px):** la misma `.cabecera` pasa a barra superior pegada arriba (`--alto-barra-superior-movil`): marca, Sincronizar y
  Copia como botones de icono (la copia, con insignia «!» si está antigua), `#abrir-hoja` (el cajón como hoja, con el contador de
  pendientes) y `#boton-mas`, que abre `#panel-mas` (Ajustes y A− A+). `.menu-principal` pasa a barra fija abajo con las páginas
  (`--alto-barra-paginas-movil`, cada una ≥ 44 px). `12-cabecera.js` mide la superior en `--alto-cabecera-fija` y la inferior en
  `--alto-barra-inferior` (`scroll-padding-top/bottom`, el cajón y las notificaciones los usan).
- **Enlaces** (Aula virtual, Excel de la clase, enlace a prácticas): ya no hay menú «Enlaces». Se editan y se abren (botón «Abrir»)
  en Ajustes › Fuentes y copias (`17-pagina-ajustes.js`). La lista `ENLACES` y `ajustes.enlaces` no cambian.
- **Una sección nueva** no necesita nada más: `pintarMenuSecciones` le añade su enlace a `.menu-principal` (y su color, `--sec`, sale de
  `01-base.css`).
- Cajón «Calendario y tareas»: sigue acoplado a la derecha en PC (pestaña `#pestana-cajon`) y como hoja en móvil; no cambia.
- Subpestañas dentro de cada página: encargo 1b (no están aquí todavía).

## Flechas para pasar de periodo

Para cambiar de semana, mes… con ← y →, una sección usa `registrarAtajoPeriodo(selectorContenedor, alAnterior, alSiguiente)`
(`05-utilidades-interfaz.js`). Solo actúa con el foco dentro del contenedor, sin Ctrl/Alt/Meta/Mayús y fuera de `input`, `textarea`,
`select`, `contenteditable` y `[role=tab]` (las subpestañas y las columnas de gráfica tienen sus propias flechas). Las flechas
visibles llevan `aria-keyshortcuts` y `title`.

## Dónde va cada cosa

```
src/js/, src/estilos/          núcleo (sus ficheros de JavaScript y CSS)
src/nucleo/                    solo este contrato
src/secciones/<sección>/js/        JavaScript de la sección
src/secciones/<sección>/estilos/   CSS de la sección
src/secciones/<sección>/pruebas/   pruebas de la sección (prueba_<sección>.py)
pruebas/ayudas.py              ayudas comunes de las pruebas
pruebas/prueba_nucleo.py       pruebas del núcleo
pruebas/prueba_navegador.py    lanza todas, en orden
```

El núcleo se quedó en `src/js/` y `src/estilos/` al separar las secciones (Etapa 7b): `construir.py` también une
`src/nucleo/js/` y `src/nucleo/estilos/`, pero mover allí los ficheros no cambiaba nada y eran muchos movimientos.
Para `construir.py`, todo lo que no está en `src/secciones/<sección>/` es del núcleo.

Cada sección tiene un `LEEME.md` con sus ficheros, lo que registra, sus datos y lo que usa del núcleo.

`construir.py` une los ficheros por el **nombre**, no por la carpeta, y en orden alfabético. Por eso
llevan número:

- 01–19: la base;
- 20–98: las páginas (los `98-…-movil.css` de cada sección van después de su CSS normal);
- `99-movil.css` y `99-arranque.js`, siempre los últimos.

Mover un fichero sin cambiarle el nombre no cambia el orden. En el CSS el orden importa: con la misma
especificidad, gana la regla que va después.

## Una sección nueva, paso a paso

1. Crea `src/secciones/<sección>/js/` y `src/secciones/<sección>/estilos/`, con números libres del 20 al 98.
2. En su JavaScript, al final, `registrarSeccion({ … })` y sus `registrarAcciones`, `registrarFormularios`…
3. Su CSS, limitado a sus piezas. Lo que también necesite otra sección va al núcleo.
4. Sus pruebas, en `src/secciones/<sección>/pruebas/prueba_<sección>.py`, con `from ayudas import *`. Se
   llaman desde `ejecutar_pruebas()`, en `pruebas/prueba_navegador.py`.
5. `python3 construir.py`: si para por un cruce, la lista dice qué fichero y qué nombre o selector.
