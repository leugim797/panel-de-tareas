# Panel de tareas

Clase, proyectos y casa en un solo sitio, para usar cada día en el ordenador y en el móvil. Lo hice porque mis tareas de clase estaban repartidas entre un Excel compartido y el campus, y las mías en otro lado.

**[Probar la demo](https://leugim797.github.io/panel-de-tareas/?demo)**, con datos ficticios que se guardan solo en tu navegador.

| Hoy | Estudios |
|---|---|
| ![Hoy en escritorio](docs/capturas/escritorio-hoy.png) | ![Estudios en escritorio](docs/capturas/escritorio-estudios.png) |
| **Proyectos** | **Hogar** |
| ![Proyectos en escritorio](docs/capturas/escritorio-proyectos.png) | ![Hogar en escritorio](docs/capturas/escritorio-hogar.png) |

En el móvil:

<img src="docs/capturas/movil-hoy.png" width="260" alt="Hoy en móvil"> <img src="docs/capturas/movil-estudios.png" width="260" alt="Estudios en móvil">

## Qué incluye

- **Hoy:** foco del día, próximas tareas, notas rápidas, hábitos y tablero semanal.
- **Estudios:** tareas de clase, asignaturas y notas, exámenes y entregas.
- **Proyectos:** tablero por estado, hoja de ruta, diario, metas y aviso de inactividad.
- **Hogar:** tareas de la casa, menú de la semana, lista de la compra y balance del mes.

Además, calendario, copia de seguridad en un archivo, dos temas, modo claro y oscuro, y tamaño de texto ajustable. La guía de uso está en [docs/MANUAL.md](docs/MANUAL.md).

## Decisiones técnicas

- **Datos separados de las páginas.** Las páginas hablan con `Store` (guardar) y `Fuentes` (leer el Excel y Canvas), nunca directamente con el almacenamiento ni con los conectores. Así puedo cambiar de dónde vienen los datos sin rehacerlas. Ver [docs/MODELO_DATOS.md](docs/MODELO_DATOS.md).
- **El Excel solo se lee.** Al principio quería que mis cambios volvieran también al Excel; al final decidí que el panel nunca escriba en él.
- **Secciones independientes.** Cada sección usa solo el núcleo común, y `python3 construir.py --cruces` lo vigila. Reglas en [src/nucleo/CONTRATO.md](src/nucleo/CONTRATO.md).
- **Accesibilidad.** Uso con teclado, foco visible, botones de 44 px, contraste comprobado y nada que se indique solo con color.
- **Pruebas en un navegador real.** Manejan el panel como lo haría una persona y simulan la fecha, para que no dependan del día en que se ejecutan.

## Cómo está hecho

HTML, CSS y JavaScript sin frameworks. Se escribe repartido en `src/` y `construir.py` lo une en un único `index.html`, que se abre con doble clic.

```
python3 construir.py              # genera index.html
python3 construir.py --comprobar  # avisa si index.html no está al día
python3 pruebas/prueba_navegador.py
```

Las pruebas necesitan Chrome o Chromium y `pip install websockets`.

La sincronización con el Excel (Microsoft 365) y Google Calendar solo funciona en la versión que uso yo, dentro de claude.ai. Aquí el panel funciona con datos propios, con el ejemplo o leyendo archivos a mano.

## Uso de la IA

Proyecto dirigido con IA. Yo decidí qué debía hacer el panel, cómo se organiza y qué datos toca, y lo probé en mi día a día. El código lo escribieron agentes de Claude Code, por etapas que fui aprobando.

## Autor

Miguel Ángel Herrera · [Portfolio](https://leugim797.github.io)
