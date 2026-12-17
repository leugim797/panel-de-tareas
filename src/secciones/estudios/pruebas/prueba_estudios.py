"""Pruebas de la sección Estudios (Etapa 7b). Solo usan las ayudas comunes (pruebas/ayudas.py), nunca las
de otra sección. Se lanzan desde pruebas/prueba_navegador.py, en su orden."""
from ayudas import *  # comprobar, Navegador, constantes y ayudas comunes

ESPERA_GUARDADO_AJUSTE_MS = 5000  # Tope para que un ajuste guardado desde su formulario llegue a leerse


# ---------------------------------------------------------------------------
# Etapa 5a: Estudios con datos propios
# ---------------------------------------------------------------------------

async def probar_logica_estudios(nav):
    # Notas en décimas
    for texto, esperado in [('7,5', 75), ('7.5', 75), ('7', 70), ('10', 100), (' 8,0 ', 80), ('0', 0), ('0,5', 5),
                            ('10,5', None), ('11', None), ('7,55', None), ('abc', None), ('', None), ('-1', None)]:
        obtenido = await nav.evaluar(f'leerNota({json.dumps(texto)})')
        comprobar(f'Leer nota «{texto}» = {esperado}', obtenido == esperado, str(obtenido))
    for decimas, esperado in [(75, '7,5'), (80, '8,0'), (100, '10,0'), (5, '0,5')]:
        comprobar(f'Formatear nota {decimas} = «{esperado}»', await nav.evaluar(f'formatearNota({decimas})') == esperado)
    comprobar('Media sin pesos, en décimas (75, 80, 45 → 6,7)', await nav.evaluar('calcularMedia([{ notaDecimas: 75 }, { notaDecimas: 80 }, { notaDecimas: 45 }])') == 67)
    comprobar('Media sin notas: null', await nav.evaluar('calcularMedia([])') is None)
    # Resumen de la tarjeta: una «por confirmar» (Excel, tipo tarea, fecha pasada, sin respuesta) no es pendiente ni «próxima»
    resumen = await nav.evaluar("""resumirAsignatura([
        { id: 'r1', origen: 'excel', tipo: 'tarea', fecha: '2026-11-01', hecha: false },
        { id: 'r2', origen: 'excel', tipo: 'tarea', fecha: '2026-11-20', hecha: false },
        { id: 'r3', origen: 'excel', tipo: 'tarea', fecha: '2026-11-02', hecha: true }], [], '2026-11-10')""")
    comprobar('Resumen de asignatura: la por confirmar no cuenta como pendiente ni como próxima',
              resumen['pendientes'] == 1 and resumen['proxima']['id'] == 'r2' and resumen['total'] == 3 and resumen['hechas'] == 1, str(resumen))
    comprobar('Por debajo de 5: 4,9 sí y 5,0 no', await nav.evaluar('estaPorDebajoDelAprobado(49) && !estaPorDebajoDelAprobado(50)'))

    # Solo las tareas evaluables llevan nota, y una sola por tarea
    sin_nota = await nav.evaluar('crearTarea({ titulo: "No evaluable", categoria: "estudios", asignatura: "matematicas" })')
    error = await nav.evaluar(f'guardarNotaDeTarea("{sin_nota["id"]}", 70).then(() => "", e => e.message)')
    comprobar('No se puede poner nota a una tarea no evaluable', 'evaluables' in error, error)
    evaluable = await nav.evaluar('crearTarea({ titulo: "Evaluable", categoria: "estudios", asignatura: "matematicas", evaluable: true, tipo: "entrega" })')
    await nav.evaluar(f'guardarNotaDeTarea("{evaluable["id"]}", 60)')
    await nav.evaluar(f'guardarNotaDeTarea("{evaluable["id"]}", 85)')
    notas = await nav.evaluar(f'store.list("notas").then(l => l.filter(n => n.tareaId === "{evaluable["id"]}"))')
    comprobar('Una sola nota por tarea (cambiarla no duplica) y con su asignatura', len(notas) == 1 and notas[0]['notaDecimas'] == 85 and notas[0]['asignaturaId'] == 'matematicas')
    await nav.evaluar(f'quitarNota("{evaluable["id"]}").then(() => borrarTarea("{evaluable["id"]}")).then(() => borrarTarea("{sin_nota["id"]}"))')

    # Cumplir a tiempo: solo evaluables con fecha; las que aún no han llegado no cuentan
    hoy = '2026-11-18'  # miércoles; se pasa como parámetro
    tareas = [
        {'id': 'a', 'evaluable': True, 'fecha': '2026-11-10', 'hecha': True, 'fechaHecha': '2026-11-10'},
        {'id': 'r', 'evaluable': True, 'fecha': '2026-11-10', 'hecha': True, 'fechaHecha': '2026-11-12'},
        {'id': 'v', 'evaluable': True, 'fecha': '2026-11-17', 'hecha': False},
        {'id': 'f', 'evaluable': True, 'fecha': '2026-11-20', 'hecha': False},
        {'id': 'n', 'evaluable': False, 'fecha': '2026-11-10', 'hecha': True, 'fechaHecha': '2026-11-15'},
        {'id': 's', 'evaluable': True, 'hecha': True, 'fechaHecha': '2026-11-15'}
    ]
    cumplir = await nav.evaluar(f'calcularCumplirATiempo({json.dumps(tareas)}, "{hoy}")')
    comprobar('Cumplir a tiempo: 1 a tiempo, 1 con retraso, 1 vencida (sin las futuras, sin fecha ni no evaluables)',
              cumplir == {'aTiempo': 1, 'conRetraso': 1, 'vencidas': 1, 'total': 3, 'porcentaje': 33}, str(cumplir))
    comprobar('Cumplir a tiempo sin datos: null (sin dividir entre cero)', await nav.evaluar(f'calcularCumplirATiempo([], "{hoy}").porcentaje') is None)
    semanas = await nav.evaluar(f'calcularCumplirPorSemana({json.dumps(tareas)}, "{hoy}")')
    comprobar('Cumplir por semana: 4 semanas por la fecha límite (null si no hay ninguna)',
              [s['lunes'] for s in semanas] == ['2026-10-26', '2026-11-02', '2026-11-09', '2026-11-16'] and [s['porcentaje'] for s in semanas] == [None, None, 50, 0], str(semanas))
    entregas = await nav.evaluar(f'calcularEntregasPorSemana([{{ tipo: "entrega", fecha: "2026-11-05", hecha: true }}, {{ tipo: "examen", fecha: "2026-11-18", hecha: false }}, {{ tipo: "tarea", fecha: "2026-11-18", hecha: false }}, {{ tipo: "entrega", fecha: "2026-11-30", hecha: false }}], "{hoy}")')
    comprobar('Entregas por semana: 2 antes, la actual y 2 después (tareas, entregas y exámenes)',
              [(s['lunes'], s['hechas'], s['pendientes']) for s in entregas] == [('2026-11-02', 1, 0), ('2026-11-09', 0, 0), ('2026-11-16', 0, 2), ('2026-11-23', 0, 0), ('2026-11-30', 0, 1)], str(entregas))

    # Exámenes de 30 días, próximos 7 días y filtros
    examenes = [{'id': 'hoy', 'titulo': 'a', 'tipo': 'examen', 'fecha': hoy, 'hecha': False},
                {'id': 'limite', 'titulo': 'b', 'tipo': 'examen', 'fecha': '2026-12-18', 'hecha': False},
                {'id': 'fuera', 'titulo': 'c', 'tipo': 'examen', 'fecha': '2026-12-19', 'hecha': False},
                {'id': 'pasado', 'titulo': 'd', 'tipo': 'examen', 'fecha': '2026-11-17', 'hecha': False},
                {'id': 'hecho', 'titulo': 'e', 'tipo': 'examen', 'fecha': '2026-11-20', 'hecha': True},
                {'id': 'entrega', 'titulo': 'f', 'tipo': 'entrega', 'fecha': '2026-11-20', 'hecha': False}]
    ids = await nav.evaluar(f'examenesProximos({json.dumps(examenes)}, "{hoy}").map(t => t.id).join()')
    comprobar('Exámenes: de hoy a dentro de 30 días, pendientes y solo exámenes', ids == 'hoy,limite', ids)
    dias = await nav.evaluar(f'calcularDiasEstudios([], "{hoy}").map(d => d.fecha)')
    comprobar('Próximos 7 días: desde hoy', dias[0] == hoy and len(dias) == 7 and dias[-1] == '2026-11-24')
    vencidas = await nav.evaluar(f'filtrarTareasEstudios({json.dumps(tareas)}, "vencidas", "{hoy}").map(t => t.id).join()')
    comprobar('Filtro «Vencidas»', vencidas == 'v', vencidas)
    hechas = await nav.evaluar(f'ordenarHechasPorFecha({json.dumps(tareas)}).map(t => t.id).join()')
    comprobar('«Hechas» por fecha: la más reciente primero', hechas == 'n,s,r,a', hechas)

    # Origen de cada tarea (texto, no solo color)
    for tarea, esperado in [({'origen': 'mia'}, 'Mía'), ({'origen': 'excel'}, 'Excel'), ({'origen': 'canvas'}, 'Canvas'),
                            ({'origen': 'mia', 'pendienteDeApuntar': True}, 'Pendiente de apuntar'),
                            ({'origen': 'mia', 'pendienteDeApuntar': True, 'apuntadaEl': '2026-11-01'}, 'Apuntada, en espera'),
                            ({'origen': 'excel', 'yaNoEstaEnFuente': True}, 'Ya no está en el Excel'),
                            ({'origen': 'canvas', 'yaNoEstaEnFuente': True}, 'Ya no está en Canvas')]:
        comprobar(f'Origen: {esperado}', await nav.evaluar(f'describirOrigen({json.dumps(tarea)})') == esperado)

    # Plan de repaso dentro del examen
    examen = await nav.evaluar('crearTarea({ titulo: "Examen de lógica", categoria: "estudios", tipo: "examen", fecha: obtenerHoy() })')
    await nav.evaluar(f'crearPlanRepaso("{examen["id"]}")')
    await nav.evaluar(f'anadirTemaRepaso("{examen["id"]}", "Tema 1").then(() => anadirTemaRepaso("{examen["id"]}", "Tema 2"))')
    plan = await nav.evaluar(f'store.get("tasks", "{examen["id"]}").then(t => t.planRepaso)')
    await nav.evaluar(f'alternarTemaRepaso("{examen["id"]}", "{plan[0]["id"]}").then(() => quitarTemaRepaso("{examen["id"]}", "{plan[1]["id"]}"))')
    plan = await nav.evaluar(f'store.get("tasks", "{examen["id"]}").then(t => t.planRepaso)')
    comprobar('Plan de repaso: añadir, marcar y quitar temas', len(plan) == 1 and plan[0]['texto'] == 'Tema 1' and plan[0]['hecho'] is True)
    await nav.evaluar(f'borrarTarea("{examen["id"]}")')

    # Copias antiguas: la nota con decimales pasa a décimas
    convertidas = await nav.evaluar('convertirColeccionesAVersionActual({ notas: [{ id: "x", tareaId: "t", nota: 7.5, fecha: "2026-10-01" }, { id: "y", tareaId: "u", notaDecimas: 60, fecha: "2026-10-01" }] }, 2).notas')
    comprobar('Copia de versión 2: nota 7,5 → 75 décimas (y las ya convertidas no cambian)',
              convertidas == [{'id': 'x', 'tareaId': 't', 'notaDecimas': 75, 'fecha': '2026-10-01'}, {'id': 'y', 'tareaId': 'u', 'notaDecimas': 60, 'fecha': '2026-10-01'}], str(convertidas))


async def probar_pagina_estudios(nav, carpeta):
    await nav.evaluar('location.hash = "#estudios"')
    await nav.esperar(800)
    await abrir_subpestana_estudios(nav, 'asignaturas')
    hoy = await nav.evaluar('obtenerHoy()')
    recuento = await nav.evaluar('[document.querySelectorAll(".tarjeta-asignatura").length, document.querySelectorAll(\'[data-clave-foco^="chip-asignatura-"]\').length]')
    # 7d: los chips (con «Todas») están en «Tareas»; en «Asignaturas» solo las tarjetas (que también filtran)
    await abrir_subpestana_estudios(nav, 'tareas')
    recuento[1] = await nav.evaluar('document.querySelectorAll(\'[data-clave-foco^="chip-asignatura-"]\').length')
    await abrir_subpestana_estudios(nav, 'asignaturas')
    comprobar('Asignaturas: las 9 tarjetas y los chips con «Todas»', recuento == [9, 10], str(recuento))
    lyl = await nav.evaluar('document.querySelector(\'.tarjeta-asignatura[data-asignatura="lengua"]\').textContent')
    comprobar('Tarjeta de Lengua y Literatura: media 8,8', 'Media 8,8' in lyl, ' '.join(lyl.split()))

    # Filtrar toda la página por una asignatura
    await nav.pulsar('.tarjeta-asignatura[data-asignatura="matematicas"]', 600)
    comprobar('Filtro por asignatura: tarjeta marcada y aviso «Quitar filtro»',
              await nav.evaluar('document.querySelector(\'.tarjeta-asignatura[data-asignatura="matematicas"]\').getAttribute("aria-pressed")') == 'true'
              and await nav.se_ve('[data-accion="quitar-filtro-asignatura"]'))
    # 7d: el foco y el registro de notas se miran en «Asignaturas» antes de pasar a «Tareas» (cambiar de subpestaña mueve el foco)
    comprobar('Filtro por asignatura: también el registro de notas', 'Lengua y Literatura' not in await nav.texto('[aria-labelledby=titulo-notas] .lista-movimientos'))
    comprobar('Filtro por asignatura: el foco sigue en la tarjeta', await nav.evaluar('document.activeElement.dataset.claveFoco') == 'tarjeta-asignatura-matematicas')
    await abrir_subpestana_estudios(nav, 'tareas')
    filas = await nav.evaluar('[...document.querySelectorAll("[data-lista=tareas-estudios] .fila-tarea")].map(f => f.textContent)')
    comprobar('Filtro por asignatura: la lista solo tiene Matemáticas', len(filas) > 0 and all('Matemáticas' in f for f in filas))
    await nav.pulsar('[data-accion="quitar-filtro-asignatura"]', 600)
    comprobar('«Quitar filtro» vuelve a todas', not await nav.se_ve('[data-accion="quitar-filtro-asignatura"]'))

    # Añadir a Estudios: plegado tras «+ Añadir»; al abrirlo, el foco va al título
    comprobar('Añadir a Estudios: plegado al entrar', not await nav.se_ve('#form-estudios')
              and await nav.evaluar('document.querySelector(\'[data-accion="abrir-anadir-estudios"]\').getAttribute("aria-expanded")') == 'false')
    await nav.pulsar('[data-accion="abrir-anadir-estudios"]', 500)
    comprobar('«+ Añadir» abre el formulario con el foco en el título', await nav.se_ve('#form-estudios') and await nav.evaluar('document.activeElement.id') == 'estudios-titulo')

    # Añadir a Estudios: examen con plan de repaso
    await nav.evaluar('document.querySelector("#form-estudios").requestSubmit()')
    await nav.esperar(200)
    comprobar('Añadir a Estudios sin título: error', await nav.se_ve('#estudios-error-titulo'))
    fecha_examen = await nav.evaluar('sumarDias(obtenerHoy(), 3)')
    await nav.evaluar(f'''(f => {{
        f.elements.titulo.value = "Examen de prueba"; f.elements.asignatura.value = "biologia"; f.elements.tipo.value = "examen";
        f.elements.fecha.value = "{fecha_examen}"; f.elements.evaluable.checked = true; f.requestSubmit();
    }})(document.querySelector("#form-estudios"))''')
    await nav.esperar(700)
    comprobar('Examen: pregunta si se crea el plan de repaso', await nav.evaluar('document.querySelector("#dialogo").open') and 'plan de repaso' in await nav.texto('#dialogo-texto'))
    await nav.pulsar_opcion_dialogo(0, 800)
    examen = await nav.evaluar('store.list("tasks").then(l => l.find(t => t.titulo === "Examen de prueba"))')
    comprobar('Examen guardado con asignatura, tipo, fecha, evaluable y plan', examen['asignatura'] == 'biologia' and examen['tipo'] == 'examen'
              and examen['fecha'] == fecha_examen and examen['evaluable'] and examen['planRepaso'] == [] and examen['origen'] == 'mia')
    # 7d: el formulario está en «Tareas» y el plan vive en «Exámenes» (semana): el foco cruza de parte hasta el primer tema
    comprobar('Plan creado: la ruta pasa a #estudios/semana', await nav.evaluar('location.hash') == '#estudios/semana')
    comprobar('Plan creado: el foco va al primer tema', await nav.evaluar('document.activeElement.dataset.claveFoco') == f'nuevo-tema-{examen["id"]}')
    await nav.evaluar(f'(f => {{ f.elements.texto.value = "Normalización"; f.requestSubmit(); }})(document.querySelector(\'[data-formulario="tema-repaso"][data-tarea="{examen["id"]}"]\'))')
    await nav.esperar(500)
    tema = (await nav.evaluar(f'store.get("tasks", "{examen["id"]}").then(t => t.planRepaso)'))[0]
    await nav.pulsar(f'[data-tema-marcar="{examen["id"]}|{tema["id"]}"]', 500)
    comprobar('Plan de repaso: tema añadido y marcado («1 de 1 temas»)', await nav.evaluar(f'store.get("tasks", "{examen["id"]}").then(t => t.planRepaso[0].hecho)')
              and '1 de 1 temas' in await nav.texto('[aria-labelledby=titulo-examenes] .lista-examenes'))
    comprobar('Examen a 3 días: cuenta atrás en naranja con icono', await nav.evaluar(f'[...document.querySelectorAll(".examen")].find(e => e.textContent.includes("Examen de prueba")).querySelector(".fecha-atencion svg") !== null'))
    comprobar('Exámenes: marcado «A prueba»', 'A prueba' in await nav.texto('#titulo-examenes + *'))
    await abrir_subpestana_estudios(nav, 'tareas')

    # «Es de clase» → Pendiente de apuntar
    await nav.evaluar('(f => { f.elements.titulo.value = "Tarea de clase"; f.elements.esDeClase.checked = true; f.requestSubmit(); })(document.querySelector("#form-estudios"))')
    await nav.esperar(600)
    comprobar('«Es de clase»: la tarea sale como «Pendiente de apuntar»', 'Pendiente de apuntar' in await nav.evaluar('[...document.querySelectorAll("[data-lista=tareas-estudios] .fila-tarea")].find(f => f.textContent.includes("Tarea de clase")).textContent'))

    # Notas: poner, error, cambiar y quitar
    await abrir_subpestana_estudios(nav, 'asignaturas')
    await nav.pulsar('[data-accion="poner-nota"][data-tarea="t01"]', 500)
    comprobar('«Poner nota»: foco en el campo', await nav.evaluar('document.activeElement.name') == 'nota')
    await nav.evaluar('(f => { f.elements.nota.value = "11"; f.requestSubmit(); })(document.querySelector(\'[data-formulario="nota"][data-tarea="t01"]\'))')
    await nav.esperar(300)
    comprobar('Nota 11: error y no se guarda', await nav.se_ve('[data-formulario="nota"] [data-error="nota"]') and await nav.evaluar('store.list("notas").then(l => !l.some(n => n.tareaId === "t01"))'))
    await nav.evaluar('(f => { f.elements.nota.value = "4,5"; f.requestSubmit(); })(document.querySelector(\'[data-formulario="nota"][data-tarea="t01"]\'))')
    await nav.esperar(600)
    comprobar('Nota 4,5: guardada como 45 y con «por debajo de 5» (con icono)',
              await nav.evaluar('store.list("notas").then(l => l.find(n => n.tareaId === "t01").notaDecimas)') == 45
              and 'por debajo de 5' in await nav.evaluar('[...document.querySelectorAll(".fila-nota")].find(f => f.textContent.includes("Trabajo Evaluable (Fracciones)")).textContent'))
    await nav.pulsar('[data-accion="poner-nota"][data-tarea="t01"]', 400)
    await nav.evaluar('(f => { f.elements.nota.value = "7.5"; f.requestSubmit(); })(document.querySelector(\'[data-formulario="nota"][data-tarea="t01"]\'))')
    await nav.esperar(600)
    comprobar('Cambiar la nota con punto («7.5»): 75', await nav.evaluar('store.list("notas").then(l => l.filter(n => n.tareaId === "t01").map(n => n.notaDecimas))') == [75])
    await nav.pulsar('[data-accion="poner-nota"][data-tarea="t01"]', 400)
    await nav.pulsar('[data-accion="quitar-nota"][data-tarea="t01"]', 600)
    comprobar('Quitar la nota', await nav.evaluar('store.list("notas").then(l => !l.some(n => n.tareaId === "t01"))'))
    comprobar('Media por asignatura con marca en el 5', await nav.evaluar('!!document.querySelector(".barra-media")') and 'Media general' in await nav.texto('main'))

    # Cumplir a tiempo: la página enseña lo que calcula la lógica
    await abrir_subpestana_estudios(nav, 'progreso')
    porcentaje = await nav.evaluar('store.list("tasks").then(l => calcularCumplirDeLasSemanas(tareasDeEstudios(l), obtenerHoy()).porcentaje)')
    comprobar('Cumplir a tiempo en pantalla', f'{porcentaje} %' in await nav.texto('#titulo-cumplir + .cifra-resumen'), str(porcentaje))

    # Lista de tareas: filtros, desmarcar, editar y borrar
    await abrir_subpestana_estudios(nav, 'tareas')
    comprobar('Tarjeta «Hechas»: la entrega de Canvas hecha a tiempo', '· a tiempo' in await nav.evaluar('[...document.querySelectorAll("[data-lista=hechas-estudios] .fila-tarea")].find(f => f.textContent.includes("Práctica 4 - Escalas 1")).textContent'))
    await nav.pulsar('[data-estudios-desmarcar="t18"]', 600)
    comprobar('Desmarcar una tarea hecha: vuelve a pendiente', await nav.evaluar('store.get("tasks", "t18").then(t => !t.hecha)'))
    await nav.evaluar('marcarTareaHecha("t18", "2026-10-24")')
    await nav.pulsar('[data-accion="filtrar-tareas-estudios"][data-filtro="vencidas"]', 500)
    # Qué tareas están vencidas depende de pruebas anteriores: se compara con lo que calcula la lógica
    vencidas = await nav.evaluar('store.list("tasks").then(l => filtrarTareasEstudios(tareasDeEstudios(l), "vencidas", obtenerHoy()).map(t => t.titulo))')
    filas = await nav.evaluar('[...document.querySelectorAll("[data-lista=tareas-estudios] .fila-tarea-titulo")].map(e => e.textContent)')
    comprobar('Filtro «Vencidas»: las que calcula la lógica', filas == vencidas, str(filas))
    await nav.pulsar('[data-accion="filtrar-tareas-estudios"][data-filtro="pendientes"]', 500)
    await nav.pulsar('[data-accion="editar-tarea-estudios"][data-tarea="t02"]', 500)
    await nav.evaluar('(f => { f.elements.tipo.value = "entrega"; f.elements.evaluable.checked = true; f.requestSubmit(); })(document.querySelector("[data-formulario=editar-tarea-estudios]"))')
    await nav.esperar(600)
    comprobar('Editar tarea de Estudios: tipo y evaluable', await nav.evaluar('store.get("tasks", "t02").then(t => t.tipo === "entrega" && t.evaluable)'))
    clase = await nav.evaluar('store.list("tasks").then(l => l.find(t => t.titulo === "Tarea de clase").id)')
    await nav.pulsar(f'[data-accion="editar-tarea-estudios"][data-tarea="{clase}"]', 500)
    await pulsar_si_hay(nav, '[data-formulario=editar-tarea-estudios] [data-accion="borrar-tarea-propia"]', 600)
    comprobar('Borrar tarea de Estudios desde «Editar» (con «Deshacer»)', await nav.evaluar(f'store.get("tasks", "{clase}")') is None and await nav.se_ve('#notificacion-accion'))
    await nav.captura(os.path.join(carpeta, 'estudios-escritorio.png'))

    # Hoy: resumen de Estudios (subpestaña «Semana»)
    await nav.evaluar('location.hash = "#hoy/semana"; 0')
    await nav.esperar(600)
    proximo = await nav.evaluar('store.list("tasks").then(l => examenesProximos(tareasDeEstudios(l), obtenerHoy())[0])')
    comprobar('Hoy: el resumen de Estudios enseña el próximo examen', await nav.evaluar(f'formatearFechaCorta("{proximo["fecha"]}")') in await nav.evaluar('document.querySelector("#titulo-resumen-estudios").parentElement.textContent'))
    await nav.evaluar(f'store.get("tasks", "{examen["id"]}").then(t => borrarTarea(t.id))')

    # Móvil
    await nav.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
    await nav.evaluar('location.hash = "#estudios"; location.reload()')
    await nav.esperar(1500)
    ancho = await nav.evaluar('document.documentElement.scrollWidth')
    comprobar('Estudios en móvil: sin scroll horizontal', ancho <= ANCHO_MOVIL, str(ancho))
    # Margen de medio píxel: el navegador a veces mide 43,99997 px en una caja de 44 px (redondeo, no un fallo)
    pequenos = await nav.evaluar(f'[...document.querySelectorAll("main button, main select, main input:not([type=checkbox]):not([type=radio]), main .opciones-chip span, main .casilla")].filter(e => e.offsetParent).filter(e => e.getBoundingClientRect().height < {TOQUE_MINIMO_PX} - 0.5).map(e => e.className || e.tagName)')
    comprobar(f'Estudios en móvil: objetivos táctiles ≥ {TOQUE_MINIMO_PX} px', len(pequenos) == 0, str(pequenos[:5]))
    await nav.captura(os.path.join(carpeta, 'estudios-movil.png'))
    await nav.enviar('Emulation.clearDeviceMetricsOverride')


async def probar_copia_estudios(nav):
    await nav.evaluar('window.descargasDePrueba = []; descargarFichero = (nombre, contenido) => window.descargasDePrueba.push({ nombre, contenido }); 0')
    await nav.evaluar('guardarNotaDeTarea("t01", 65)')
    await nav.evaluar('exportarCopia()')
    copia = json.loads(await nav.evaluar('window.descargasDePrueba.find(d => d.nombre.endsWith(".json")).contenido'))
    col = copia['colecciones']
    comprobar('Copia: notas en décimas, planes de repaso y alias de asignaturas',
              any(n.get('notaDecimas') == 65 for n in col['notas']) and any(t.get('planRepaso') for t in col['tasks'])
              and all('aliasExcel' in a for a in col['asignaturas']) and 'cambiosFuentes' in col)
    comprobar('Copia: ya no lleva la colección «practicas» (las prácticas son tareas)', 'practicas' not in col, str(sorted(col)))
    await nav.evaluar('borrarTodosLosDatos(); 0')
    await nav.esperar(300)
    await nav.pulsar_opcion_dialogo(0, 1500)
    # Una copia antigua todavía lleva «practicas»: se importa igual y esa colección se ignora
    copia_antigua = {**copia, 'colecciones': {**col, 'practicas': [{'id': 'pr-antigua', 'asignaturaId': 'matematicas', 'nombre': 'Práctica antigua', 'estado': 'realizada', 'revisada': True}]}}
    await nav.evaluar('window.avisoImportar = ""; window.avisarAntesDeImportar = mostrarNotificacion; mostrarNotificacion = (texto, ...resto) => { window.avisoImportar += texto; return window.avisarAntesDeImportar(texto, ...resto); }; 0')
    await nav.evaluar('pedirFicheroJSON = async () => (' + json.dumps(copia_antigua) + ')')
    await nav.evaluar('importarCopia()')
    await nav.esperar(1500)
    aviso_importar = await nav.evaluar('window.avisoImportar') or ''
    await nav.evaluar('mostrarNotificacion = window.avisarAntesDeImportar; 0')
    comprobar('Copia antigua con «practicas»: se importa sin error y esa colección no se guarda',
              'No se pudo importar' not in aviso_importar and await nav.evaluar('localStorage.getItem("panel:practicas") === null'), aviso_importar)
    iguales = True
    for nombre in ['tasks', 'notas', 'asignaturas']:
        restaurados = sorted(await nav.evaluar(f'store.list("{nombre}")'), key=lambda d: d['id'])
        iguales = iguales and restaurados == sorted(col[nombre], key=lambda d: d['id'])
    comprobar('Copia de Estudios: se restaura sin perder nada', iguales)


async def probar_resumen_sin_repetidas(nav):
    """Revisión de la versión 21 (I-15): el resumen .md enseña las tareas como la lista de Estudios. No salen las
    descartadas (por ejemplo, las fantasma de Canvas ya limpiadas) ni las de Canvas unidas a una del Excel; la del Excel
    lleva «También en Canvas». La copia .json no pierde nada. No depende del día ni del estado. Todo inventado."""
    t = lambda id_, titulo, fecha, origen, **extra: {'id': id_, 'titulo': titulo, 'categoria': 'estudios', 'asignatura': 'asig-inventada',
                                                     'fecha': fecha, 'origen': origen, 'hecha': False, 'tipo': 'entrega', **extra}
    tareas = [t('x1', 'Informe inventado', '2030-03-11', 'excel'),
              t('c1', 'Asignatura Inventada: Informe inventado', '2030-03-11', 'canvas', descartada=True, fantasmaDelPanel=True),
              t('x2', '5- Práctica inventada', '2030-03-12', 'excel'),
              t('c2', '5 - Práctica inventada', '2030-03-13', 'canvas', fechaSinCorregir='2030-03-12', unidaA='x2'),
              t('c3', 'Asignatura Inventada: 5 - Práctica inventada', '2030-03-13', 'canvas', descartada=True, fantasmaDelPanel=True),
              t('c4', 'Cuestionario solo en Canvas', '2030-03-14', 'canvas')]
    r = await nav.evaluar(f'''(() => {{
        const colecciones = Object.fromEntries(COLECCIONES.map((nombre) => [nombre, []]));
        colecciones.tasks = {json.dumps(tareas)};
        colecciones.asignaturas = [{{ id: 'asig-inventada', nombre: 'Asignatura Inventada' }}];
        const md = crearResumenMarkdown(colecciones, '2030-03-10');
        return {{ lineas: md.split('\\n').filter((linea) => linea.startsWith('- [ ]')), tareasEnLaCopia: colecciones.tasks.length }};
    }})()''') or {}
    lineas = r.get('lineas') or []
    comprobar('Resumen .md: sin las descartadas (fantasma de Canvas limpiadas) ni las de Canvas unidas a una del Excel',
              [linea.split(' (')[0] for linea in lineas] == ['- [ ] Informe inventado', '- [ ] 5- Práctica inventada', '- [ ] Cuestionario solo en Canvas']
              and r.get('tareasEnLaCopia') == len(tareas), str(r))
    comprobar('Resumen .md: la del Excel con pareja en Canvas lleva «También en Canvas», como en la lista; las demás no',
              '- [ ] 5- Práctica inventada (2030-03-12 · Asignatura Inventada · También en Canvas)' in lineas
              and sum('También en Canvas' in linea for linea in lineas) == 1, str(lineas))


async def probar_sincronizacion(nav, carpeta):
    agenda = leer_fichero_ejemplo('agenda-ejemplo.txt')
    await nav.evaluar(f'simularHoy("{DIA_AGENDA_EJEMPLO}")')
    await nav.evaluar('location.hash = "#estudios"')
    await nav.esperar(800)
    await abrir_subpestana_estudios(nav, 'fuentes')
    comprobar('Estado de las fuentes: sin leer nunca, y el calendario «Panel de tareas» dice que solo funciona con el conector (fuera de claude.ai)',
              'Sin leer nunca' in await nav.texto('[aria-labelledby=titulo-fuentes]')
              and 'Solo funciona dentro de claude.ai, con el conector de Google Calendar.' in (await nav.texto('#estado-calendario-panel') or ''))
    # El hueco de las prácticas se quitó al llegar su lectura (Prácticas 3/3): ahora su estado va en Estado de las fuentes
    # Desde la 6d, «Novedades en las carpetas» ocupa el sitio del hueco «Últimas modificaciones en las carpetas»
    comprobar('Novedades en las carpetas en el sitio del hueco (y los huecos de carpetas y prácticas ya no están)',
              'Novedades en las carpetas' in await nav.texto('main') and 'Últimas modificaciones en las carpetas' not in await nav.texto('main')
              and 'Tus prácticas en el Excel' not in await nav.texto('main'))
    notas_antes = await nav.evaluar('store.list("notas").then(l => l.length)')
    plan_antes = await nav.evaluar('store.get("tasks", "t04").then(t => t.planRepaso)')
    hechas_antes = await nav.evaluar('store.list("tasks").then(l => l.filter(t => t.hecha && !t.autoCompletada).map(t => t.id + t.fecha).sort())')

    # Primera lectura (desde la pantalla): carga inicial, un solo resumen y ningún cambio apuntado
    await nav.pulsar('[data-accion="pegar-excel"]', 400)
    comprobar('«Pegar filas de la Agenda»: abre el cuadro con el foco', await nav.evaluar('document.activeElement.id') == 'pegar-excel-texto')
    await nav.evaluar(f'(f => {{ f.elements.texto.value = {json.dumps(agenda)}; f.requestSubmit(); }})(document.querySelector("#form-pegar-excel"))')
    await nav.esperar(1200)
    comprobar('Primera lectura: «tareas importadas (carga inicial)»', 'importada' in await nav.texto('#notificacion') and 'carga inicial' in await nav.texto('#notificacion'), await nav.texto('#notificacion'))
    comprobar('Primera lectura: no llena «Cambios desde la última lectura»', await nav.evaluar('store.list("cambiosFuentes").then(l => l.length)') == 0 and not await nav.se_ve('#titulo-cambios-fuentes'))
    comprobar('Primera lectura: las tareas ya conocidas no se duplican', await nav.evaluar('store.list("tasks").then(l => l.filter(t => t.titulo === "Test Tema 2.1 Final" && t.asignatura === "matematicas").length)') == 1)
    presentacion = await nav.evaluar('store.list("tasks").then(l => l.find(t => t.titulo === "Presentación de ecosistemas"))')
    comprobar('Primera lectura: la fila nueva entra sin fecha y con su asignatura', presentacion and presentacion['origen'] == 'excel' and presentacion['asignatura'] == 'biologia' and 'fecha' not in presentacion)
    fuentes_texto = await nav.texto('[aria-labelledby=titulo-fuentes]')
    comprobar('Estado (K): el Excel dice «Leído hoy a las HH:MM (hace …)» y cómo se lee (conector en claude.ai o a mano), sin «la lectura automática llega en la Etapa 6»',
              re.search(r'Leído hoy a las \d\d:\d\d \(hace [^)]+\)\. En claude\.ai se lee solo con «Sincronizar ahora»', fuentes_texto) is not None and 'A mano: pega las filas de la Agenda o elige un .csv.' in fuentes_texto
              and 'Etapa' not in fuentes_texto and '(a mano)' not in fuentes_texto, fuentes_texto[:300])

    # Segunda lectura: una fecha cambiada, una fila que desaparece, una nueva, una pendiente que ya está
    # y una fila nueva que se parece a una tarea tuya (misma asignatura y fecha)
    fecha_t10 = await nav.evaluar('store.get("tasks", "t10").then(t => t.fecha)')
    fecha_t11 = await nav.evaluar('store.get("tasks", "t11").then(t => t.fecha)')
    filas = [l for l in agenda.split('\n') if 'Gráficas' not in l]
    filas = [l.replace('Trabajo Evaluable (Comentario)\t13/11/2026', 'Trabajo Evaluable (Comentario)\t20/11/2026') for l in filas]
    # «Fila repetida» va en dos días sin ninguna tarea de Matemáticas: los datos de ejemplo se mueven con el día real y,
    # el 12 nov, la tuya t10 caía el 21 nov; la fila se emparejaba con ella y salía una sugerencia de más
    dias_repetida = await nav.evaluar('''store.list("tasks").then(l => {
        const ocupadas = l.filter(t => t.asignatura === "matematicas").map(t => t.fecha);
        const libres = [];
        for (let dia = "2026-11-20"; libres.length < 2; dia = sumarDias(dia, 1)) if (!ocupadas.includes(dia)) libres.push(dia);
        return libres; })''')
    filas += [f'Biología\tCuestionario de la célula\t{a_dma(fecha_t11)}', f'Matemáticas\tEjercicios del tema 4\t{a_dma(fecha_t10)}',
              'Química\tFila con asignatura desconocida\t20/11/2026', f'Matemáticas\tFila repetida\t{a_dma(dias_repetida[0])}',
              f'Matemáticas\tFila repetida\t{a_dma(dias_repetida[1])}']
    segunda = '\n'.join(filas)
    resumen = await nav.evaluar(f'fuentes.leerExcel({{ texto: {json.dumps(segunda)} }}).then(r => sincronizarFuente("excel", r.filas))')
    comprobar('Segunda lectura: 4 nuevas (la repetida cuenta una vez), 1 fecha cambiada, 1 ya no está, 1 pendiente resuelta, 1 sugerencia, 1 sin asignatura',
              {k: resumen[k] for k in ['primeraLectura', 'nuevas', 'fechasCambiadas', 'yaNoEstan', 'resueltas', 'sugerencias', 'sinAsignatura']}
              == {'primeraLectura': False, 'nuevas': 3, 'fechasCambiadas': 1, 'yaNoEstan': 1, 'resueltas': 1, 'sugerencias': 1, 'sinAsignatura': 1}, str(resumen))
    comprobar('Fila repetida en el Excel: una sola tarea', await nav.evaluar('store.list("tasks").then(l => l.filter(t => t.titulo === "Fila repetida").length)') == 1)
    cambios = await nav.evaluar('store.list("cambiosFuentes").then(l => l.map(c => c.tipo).sort().join())')
    comprobar('Cambios apuntados: nuevas, fecha cambiada y eliminada', cambios == 'eliminada,fecha-cambiada,nueva,nueva,nueva', cambios)
    graficas = await nav.evaluar('store.get("tasks", "t08")')
    comprobar('La fila que desaparece: «Ya no está en el Excel», no se borra', graficas and graficas['yaNoEstaEnFuente'] is True)
    comprobar('Fecha cambiada en la tarea', await nav.evaluar('store.get("tasks", "t12").then(t => t.fecha)') == '2026-11-20')
    sql = await nav.evaluar('store.get("tasks", "t11")')
    comprobar('Pendiente de apuntar que ya está en el Excel: pasa a origen Excel', sql['origen'] == 'excel' and not sql['pendienteDeApuntar'])
    comprobar('Una lectura nunca toca notas, planes de repaso ni tareas hechas (las completadas por su fecha se prueban aparte)',
              await nav.evaluar('store.list("notas").then(l => l.length)') == notas_antes
              and await nav.evaluar('store.get("tasks", "t04").then(t => t.planRepaso)') == plan_antes
              and await nav.evaluar('store.list("tasks").then(l => l.filter(t => t.hecha && !t.autoCompletada).map(t => t.id + t.fecha).sort())') == hechas_antes)
    sin_asignatura = await nav.evaluar('store.list("tasks").then(l => l.find(t => t.titulo === "Fila con asignatura desconocida"))')
    comprobar('Asignatura desconocida: entra sin asignatura', sin_asignatura and 'asignatura' not in sin_asignatura)

    # Pantalla: cambios, «¿Es la misma tarea?» y pendientes de apuntar
    await nav.esperar(500)
    comprobar('«Cambios desde la última lectura» con sus filas', await nav.se_ve('#titulo-cambios-fuentes')
              and 'Fila eliminada' in await nav.texto('[aria-labelledby=titulo-cambios-fuentes]') and 'Fecha cambiada' in await nav.texto('[aria-labelledby=titulo-cambios-fuentes]'))
    await nav.pulsar('[data-accion="marcar-cambios-vistos"]', 600)
    comprobar('«Marcar todo como visto» oculta el bloque', not await nav.se_ve('#titulo-cambios-fuentes') and await nav.evaluar('store.list("cambiosFuentes").then(l => l.every(c => c.visto))'))
    comprobar('«¿Es la misma tarea?»: la pareja con tu tarea', 'Ejercicios tema 4' in await nav.texto('[aria-labelledby=titulo-misma-tarea]') and 'Ejercicios del tema 4' in await nav.texto('[aria-labelledby=titulo-misma-tarea]'))
    await nav.evaluar('editarTareaEstudios("t10", { titulo: "Ejercicios tema 4", asignatura: "matematicas", tipo: "tarea", fecha: null, evaluable: true }).then(() => store.get("tasks", "t10")).then(t => store.set("tasks", "t10", { ...t, fecha: ' + json.dumps(fecha_t10) + ', planRepaso: [{ id: "p", texto: "Plan", hecho: false }] })).then(() => guardarNotaDeTarea("t10", 90))')
    duplicada = await nav.evaluar('store.list("tasks").then(l => l.find(t => t.posibleMismaQue === "t10").id)')
    await nav.esperar(500)
    await nav.pulsar(f'[data-accion="enlazar-misma"][data-tarea="{duplicada}"]', 700)
    enlazada = await nav.evaluar('store.get("tasks", "t10")')
    comprobar('«Sí, enlazar»: tu tarea pasa al Excel con su título y conserva nota y plan',
              enlazada['origen'] == 'excel' and enlazada['titulo'] == 'Ejercicios del tema 4' and enlazada['planRepaso'][0]['texto'] == 'Plan'
              and await nav.evaluar('store.list("notas").then(l => l.find(n => n.tareaId === "t10").notaDecimas)') == 90
              and await nav.evaluar(f'store.get("tasks", "{duplicada}")') is None)
    comprobar('Tras enlazar, el cambio «nueva» apunta a tu tarea', await nav.evaluar('store.list("cambiosFuentes").then(l => l.some(c => c.tareaId === "t10"))'))

    # «No, son distintas»: no vuelve a preguntar
    # Un día sin otra tarea de Filosofía: los datos de ejemplo se mueven con el día real y, el 11 nov, la tarea de
    # ejemplo t02 caía justo en hoy + 9; la fila nueva se emparejaba con ella y no con «Leer el capítulo 3»
    fecha_lectura = await nav.evaluar('''store.list("tasks").then(l => {
        const ocupadas = l.filter(t => t.asignatura === "filosofia").map(t => t.fecha);
        let dia = sumarDias(obtenerHoy(), 9);
        while (ocupadas.includes(dia)) dia = sumarDias(dia, 1);
        return dia; })''')
    await nav.evaluar(f'crearTarea({{ titulo: "Leer el capítulo 3", categoria: "estudios", asignatura: "filosofia", fecha: "{fecha_lectura}" }})')
    tercera = segunda + f'\nFilosofía\tLectura del capítulo 3\t{a_dma(fecha_lectura)}\nMatemáticas\tTrabajo Evaluable (Gráficas)\t06/11/2026'
    resumen = await nav.evaluar(f'fuentes.leerExcel({{ texto: {json.dumps(tercera)} }}).then(r => sincronizarFuente("excel", r.filas))')
    comprobar('Tercera lectura: la fila que vuelve pierde «Ya no está» sin crear un cambio',
              await nav.evaluar('store.get("tasks", "t08").then(t => !t.yaNoEstaEnFuente)') and resumen['nuevas'] == 1, str(resumen))
    await nav.esperar(500)
    otra = await nav.evaluar('store.list("tasks").then(l => l.find(t => t.titulo === "Lectura del capítulo 3").id)')
    await nav.pulsar(f'[data-accion="rechazar-misma"][data-tarea="{otra}"]', 600)
    comprobar('«No, son distintas»: se apunta en tu tarea', await nav.evaluar(f'store.list("tasks").then(l => l.find(t => t.titulo === "Leer el capítulo 3").noEsLaMismaQue)') == [otra])
    await nav.evaluar(f'fuentes.leerExcel({{ texto: {json.dumps(tercera)} }}).then(r => sincronizarFuente("excel", r.filas))')
    comprobar('«No, son distintas»: la siguiente lectura no vuelve a preguntar', await nav.evaluar('store.list("tasks").then(l => l.filter(t => t.posibleMismaQue).length)') == 0)

    # Pendientes de apuntar: Copiar fila, Copiar todas, Ya la apunté y Devolver a Mía
    await abrir_subpestana_estudios(nav, 'semana')
    await nav.evaluar('guardarAjuste({ enlaces: { excel: "https://ejemplo.org/excel-de-clase" } })')
    clase = await nav.evaluar(f'crearTarea({{ titulo: "Práctica de redes", categoria: "estudios", asignatura: "musica", fecha: "{fecha_lectura}", evaluable: true, esDeClase: true }})')
    otra_clase = await nav.evaluar('crearTarea({ titulo: "Memoria final", categoria: "estudios", asignatura: "matematicas", esDeClase: true })')
    await nav.esperar(600)
    comprobar('Pendientes de apuntar: contador y «Abrir el Excel» con el enlace de Ajustes',
              await nav.se_ve('#titulo-pendientes-apuntar') and await nav.evaluar('document.querySelector(\'[aria-labelledby=titulo-pendientes-apuntar] a.boton\').href') == 'https://ejemplo.org/excel-de-clase')
    await nav.evaluar('window.copiadoEnPrueba = null; copiarAlPortapapeles = async (texto) => { window.copiadoEnPrueba = texto; return true; }; 0')
    await nav.pulsar(f'[data-accion="copiar-fila"][data-tarea="{clase["id"]}"]', 400)
    comprobar('Copiar fila: asignatura, tarea y fecha separadas por tabuladores', await nav.evaluar('window.copiadoEnPrueba') == f'Música\tPráctica de redes\t{a_dma(fecha_lectura)}')
    await nav.pulsar('[data-accion="copiar-todas"]', 400)
    copiadas = (await nav.evaluar('window.copiadoEnPrueba')).split('\n')
    comprobar('Copiar todas: una línea por pendiente (la sin fecha, con la fecha vacía)', 'Matemáticas\tMemoria final\t' in copiadas and len(copiadas) >= 2, str(copiadas))
    await nav.pulsar(f'[data-accion="ya-la-apunte"][data-tarea="{clase["id"]}"]', 600)
    comprobar('«Ya la apunté»: «Apuntada, en espera»', 'Apuntada, en espera' in await nav.texto('[aria-labelledby=titulo-pendientes-apuntar]')
              and await nav.evaluar(f'store.get("tasks", "{clase["id"]}").then(t => t.apuntadaEl === obtenerHoy())'))
    await nav.pulsar(f'[data-accion="devolver-a-mia"][data-tarea="{clase["id"]}"]', 600)
    devuelta = await nav.evaluar(f'store.get("tasks", "{clase["id"]}")')
    comprobar('«Devolver a Mía»: deja de ser de clase', devuelta['origen'] == 'mia' and not devuelta['pendienteDeApuntar'] and 'apuntadaEl' not in devuelta)
    comprobar('«Devolver a Mía»: el foco queda en la subpestaña Fuentes, no en el body', await nav.evaluar('document.activeElement.id') == 'subpestana-fuentes')
    await nav.evaluar(f'marcarApuntada("{otra_clase["id"]}")')
    cuarta = tercera + '\nMatemáticas\tMemoria final\t'
    await nav.evaluar(f'fuentes.leerExcel({{ texto: {json.dumps(cuarta)} }}).then(r => sincronizarFuente("excel", r.filas))')
    resuelta = await nav.evaluar(f'store.get("tasks", "{otra_clase["id"]}")')
    comprobar('Apuntada en espera: la lectura que la encuentra la pasa a Excel', resuelta['origen'] == 'excel' and 'apuntadaEl' not in resuelta)

    # Canvas: subir el .ics (primera lectura = carga inicial), sin duplicar las que ya había
    await abrir_subpestana_estudios(nav, 'fuentes')
    await nav.evaluar('pedirFicheroTexto = async () => ({ nombre: "canvas.ics", texto: ' + json.dumps(leer_fichero_ejemplo('canvas-ejemplo.ics')) + ' }); 0')
    await nav.pulsar('[data-accion="subir-ics"]', 1000)
    comprobar('Canvas: carga inicial con un solo resumen', 'Canvas: 2 tareas importadas (carga inicial)' in await nav.texto('#notificacion'), await nav.texto('#notificacion'))
    comprobar('Canvas: las del ejemplo no se duplican', await nav.evaluar('store.list("tasks").then(l => l.filter(t => t.titulo === "Entregable Sesión 2 · Luz y encuadre").length)') == 1)
    test = await nav.evaluar('store.list("tasks").then(l => l.find(t => t.titulo === "Test Tema 2 Final"))')
    comprobar('Canvas: asignatura por su nombre completo y examen evaluable', test['asignatura'] == 'filosofia' and test['tipo'] == 'examen' and test['evaluable'] and test['origen'] == 'canvas' and test['idFuente'] == 'evento-ejemplo-4')
    campos_canvas = await nav.evaluar('store.list("tasks").then(l => [...new Set(l.filter(t => t.origen === "canvas").flatMap(t => Object.keys(t)))].sort())')
    permitidos = {'id', 'titulo', 'categoria', 'origen', 'tipo', 'evaluable', 'hecha', 'pendienteDeApuntar', 'claveFuente', 'creada',
                  'asignatura', 'fecha', 'idFuente', 'fechaHecha', 'aTiempo', 'yaNoEstaEnFuente', 'posibleMismaQue', 'asignaturaEnFuente'}
    guardado = (await nav.evaluar('JSON.stringify(localStorage)')).lower()
    comprobar('Canvas: no se guarda ningún enlace del calendario (ni campos de más)',
              set(campos_canvas) <= permitidos and not any(rastro in guardado for rastro in ['webcal', 'instructure', '.ics']), str(campos_canvas))
    await abrir_subpestana_estudios(nav, 'tareas')
    comprobar('Lista de tareas: el origen «Ya no está» y «Canvas» en texto', 'Canvas' in await nav.texto('[data-lista=tareas-estudios]'))

    # «Sincronizar ahora» de la cabecera, sin conector: lleva a Estudios
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(500)
    await nav.pulsar('#boton-sincronizar', 900)
    comprobar('«Sincronizar ahora» sin conector: lleva a Estado de las fuentes', await nav.evaluar('location.hash') == '#estudios/fuentes'   # 7d: ahora salta a la subpestaña Fuentes
              and await nav.evaluar('document.activeElement.dataset.claveFoco') == 'pegar-excel' and 'Sin conector' in await nav.texto('#notificacion'))
    await nav.captura(os.path.join(carpeta, 'estudios-fuentes.png'))

    await nav.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
    await nav.evaluar('location.reload()')
    await nav.esperar(1500)
    ancho = await nav.evaluar('document.documentElement.scrollWidth')
    comprobar('Estudios con las fuentes en móvil: sin scroll horizontal', ancho <= ANCHO_MOVIL, str(ancho))
    # Margen de medio píxel: el navegador a veces mide 43,99997 px en una caja de 44 px (redondeo, no un fallo)
    pequenos = await nav.evaluar(f'[...document.querySelectorAll("main button, main a.boton, main select, main input:not([type=checkbox]):not([type=radio]), main .opciones-chip span, main .casilla")].filter(e => e.offsetParent).filter(e => e.getBoundingClientRect().height < {TOQUE_MINIMO_PX} - 0.5).map(e => e.className || e.tagName)')
    comprobar(f'Estudios con las fuentes en móvil: objetivos ≥ {TOQUE_MINIMO_PX} px', len(pequenos) == 0, str(pequenos[:5]))
    await nav.enviar('Emulation.clearDeviceMetricsOverride')
    return cuarta


# ---------------------------------------------------------------------------
# Paso 5c: orden de Estudios, línea de estado y alias
# ---------------------------------------------------------------------------

async def probar_orden_estudios(nav):
    await nav.evaluar('location.hash = "#estudios"; location.reload()')
    await nav.esperar(1500)
    # Para ver todos los bloques: una pendiente de apuntar y un cambio sin ver
    clase = await nav.evaluar('crearTarea({ titulo: "Para ver el orden", categoria: "estudios", asignatura: "musica", esDeClase: true })')
    await nav.evaluar('store.set("cambiosFuentes", "c-orden", { id: "c-orden", fuente: "excel", tipo: "nueva", tareaId: "t01", titulo: "Cambio de prueba", detalle: { despues: null }, fecha: obtenerHoy(), visto: false })')
    await nav.esperar(600)
    # 7d: los bloques se reparten en subpestañas; se recogen en el orden de las subpestañas y dentro de cada una
    esperado = ['titulo-pendientes-apuntar', 'titulo-proximos-estudios', 'titulo-examenes', 'titulo-tareas-estudios', 'titulo-anadir-estudios',
                'titulo-asignaturas', 'titulo-notas', 'titulo-cumplir', 'titulo-entregas-semana', 'titulo-fuentes',
                'titulo-cambios-fuentes', 'titulo-novedades-carpetas']
    titulos = []
    for subpestana in ['semana', 'tareas', 'asignaturas', 'progreso', 'fuentes']:
        await abrir_subpestana_estudios(nav, subpestana)
        titulos += [t for t in await nav.evaluar('[...document.querySelectorAll("main h2")].map(h => h.id || h.textContent.trim())') if t in esperado]
        if subpestana == 'tareas':
            chips_con_tareas = await nav.evaluar('!!document.querySelector(\'[aria-labelledby=titulo-tareas-estudios] [data-clave-foco="chip-asignatura-todas"]\')')
        if subpestana == 'asignaturas':
            sin_chips_en_asignaturas = await nav.evaluar('!document.querySelector(\'[aria-labelledby=titulo-asignaturas] .boton-filtro\')')
        comprobar(f'Estudios › {subpestana}: la línea de estado va antes que todo', await nav.evaluar('document.querySelector(".linea-estado-fuentes").compareDocumentPosition(document.querySelector("main h2")) & Node.DOCUMENT_POSITION_FOLLOWING') > 0)
    comprobar('Estudios: los bloques en el orden del paso 5c', titulos == esperado, str(titulos))
    comprobar('Los chips de asignatura van con la lista de tareas', chips_con_tareas and sin_chips_en_asignaturas)
    await nav.evaluar(f'borrarTarea("{clase["id"]}").then(() => store.remove("cambiosFuentes", "c-orden"))')
    await nav.esperar(500)


async def probar_linea_estado(nav, carpeta):
    async def con_lecturas(dias_excel, dias_canvas):
        await nav.evaluar(js_ultimas_lecturas(dias_excel, dias_canvas))
        await nav.esperar(500)
        return await texto_linea_estado(nav)
    avisos = lambda: nav.evaluar('[...document.querySelectorAll(".estado-fuente-aviso")].filter(e => e.querySelector("svg")).length')
    comprobar('Línea de estado: «sin leer nunca» (en naranja con icono)', await con_lecturas(None, None) == 'Excel: sin leer nunca · Canvas: sin leer nunca' and await avisos() == 2)
    comprobar('Línea de estado: «Excel: hace 3 días · Canvas: hoy»', await con_lecturas(3, 0) == 'Excel: hace 3 días · Canvas: hoy' and await avisos() == 0)
    comprobar('Línea de estado: con 6 días todavía no está desactualizada', await con_lecturas(6, 1) == 'Excel: hace 6 días · Canvas: ayer' and await avisos() == 0)
    texto = await con_lecturas(7, 0)
    comprobar('Línea de estado: con 7 días justos, «desactualizado» en naranja con icono', texto == 'Excel: hace 7 días · desactualizado · Canvas: hoy' and await avisos() == 1, texto)
    comprobar('Línea de estado: un solo botón, sin más botones dentro', await nav.evaluar('document.querySelectorAll(".linea-estado-fuentes button, .linea-estado-fuentes a").length') == 0
              and 'Ir a Estado de las fuentes' in await nav.evaluar('document.querySelector(".linea-estado-fuentes").getAttribute("aria-label")'))
    await nav.pulsar('.linea-estado-fuentes', 500)
    comprobar('Pulsar la línea de estado lleva al bloque completo (con el foco)', await nav.evaluar('document.activeElement.id') == 'titulo-fuentes'
              and await nav.evaluar('document.querySelector("#titulo-fuentes").getBoundingClientRect().top') < ALTO_MOVIL)

    await nav.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
    await nav.evaluar('location.reload()')
    await nav.esperar(1500)
    comprobar('Línea de estado en móvil: «Excel 3 d · Canvas hoy»', await con_lecturas(3, 0) == 'Excel 3 d · Canvas hoy')
    # En móvil «desactualizado» sale una vez, tras la última fuente desactualizada. Se prueba también en un móvil estrecho.
    casos = [(None, None, 'Excel sin leer nunca · Canvas sin leer nunca', 2), (9, 0, 'Excel 9 d desactualizado · Canvas hoy', 1),
             (0, 8, 'Excel hoy · Canvas 8 d desactualizado', 1), (12, 30, 'Excel 12 d · Canvas 30 d desactualizados', 2),
             (120, 365, 'Excel 120 d · Canvas 365 d desactualizados', 2)]
    for ancho_movil in [ANCHO_MOVIL, ANCHO_MOVIL_ESTRECHO]:
        await nav.enviar('Emulation.setDeviceMetricsOverride', width=ancho_movil, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
        for dias_excel, dias_canvas, esperado, naranjas in casos:
            texto = await con_lecturas(dias_excel, dias_canvas)
            cabe = await nav.evaluar('(b => b.scrollWidth <= b.clientWidth && [...b.querySelectorAll(".estado-fuente")].every(e => e.getClientRects().length === 1 && e.getBoundingClientRect().height < 30))(document.querySelector(".linea-estado-fuentes"))')
            ancho = await nav.evaluar('document.documentElement.scrollWidth')
            comprobar(f'Línea de estado en móvil de {ancho_movil} px («{esperado}»): una línea, entera y sin scroll horizontal',
                      texto == esperado and cabe and ancho <= ancho_movil and await avisos() == naranjas, f'{texto} {ancho}')
        await nav.captura(os.path.join(carpeta, f'estudios-linea-estado-movil-{ancho_movil}.png'))
    await nav.enviar('Emulation.clearDeviceMetricsOverride')
    await nav.evaluar(js_ultimas_lecturas(0, 0))
    await nav.evaluar('location.reload()')
    await nav.esperar(1500)


async def probar_alias(nav, ultima_lectura_excel):
    await nav.evaluar(f'simularHoy("{DIA_AGENDA_EJEMPLO}")')  # Vuelve a leer la Agenda de ejemplo (ver DIA_AGENDA_EJEMPLO)
    # Lógica: un alias no puede ser nombre ni alias de otra asignatura (sin distinguir mayúsculas)
    choque = await nav.evaluar('store.list("asignaturas").then(l => buscarChoqueDeAlias("musica", { aliasExcel: ["matemáticas"], aliasCanvas: [] }, l))')
    comprobar('Alias que es el nombre de otra asignatura: choque', choque and choque['otra']['id'] == 'matematicas' and choque['alias'] == 'matemáticas', str(choque))
    comprobar('Alias propios repetidos entre Excel y Canvas: sin choque', await nav.evaluar('store.list("asignaturas").then(l => buscarChoqueDeAlias("musica", { aliasExcel: ["SI"], aliasCanvas: ["SI", "Música"] }, l))') is None)

    # Pantalla: «Editar alias» en la tarjeta
    await abrir_subpestana_estudios(nav, 'asignaturas')
    await nav.pulsar('[data-accion="editar-alias"][data-asignatura="musica"]', 500)
    comprobar('«Editar alias»: formulario en la tarjeta con el foco en «Nombres en el Excel»', await nav.se_ve('[data-formulario="alias"][data-asignatura="musica"]')
              and await nav.evaluar('document.activeElement.id') == 'alias-aliasExcel-musica'
              and 'Nombres en Canvas' in await nav.texto('[data-formulario="alias"]'))
    antes = await nav.evaluar('store.get("asignaturas", "musica")')
    await nav.evaluar('(f => { f.elements.aliasExcel.value = "SI, Matemáticas"; f.requestSubmit(); })(document.querySelector(\'[data-formulario="alias"]\'))')
    await nav.esperar(500)
    comprobar('Alias que choca: error y no se guarda', await nav.se_ve('[data-formulario="alias"] [data-error="alias"]')
              and 'Matemáticas' in await nav.texto('[data-formulario="alias"] [data-error="alias"]')
              and await nav.evaluar('store.get("asignaturas", "musica")') == antes)
    excel_antes = ', '.join(antes.get('aliasExcel', []))
    await nav.evaluar(f'(f => {{ f.elements.aliasExcel.value = {json.dumps(excel_antes + ", SI, si ,  ")}; f.elements.aliasCanvas.value = "Sistemas 1º Clase"; f.requestSubmit(); }})(document.querySelector(\'[data-formulario="alias"]\'))')
    await nav.esperar(600)
    despues = await nav.evaluar('store.get("asignaturas", "musica")')
    comprobar('Alias guardados: limpios, sin vacíos ni repetidos', despues['aliasExcel'] == antes.get('aliasExcel', []) + ['SI'] and despues['aliasCanvas'] == ['Sistemas 1º Clase'], str(despues))
    comprobar('Tras guardar, el formulario se cierra y el foco vuelve a «Editar alias»', not await nav.se_ve('[data-formulario="alias"]')
              and await nav.evaluar('document.activeElement.dataset.claveFoco') == 'editar-alias-musica')
    comprobar('Un alias nuevo reconoce la asignatura al leer', await nav.evaluar('store.list("asignaturas").then(l => asignaturaDeFuente("si", "excel", l))') == 'musica')

    # «Sin asignatura»: asignar en un paso y guardar el nombre como alias
    huerfana = await nav.evaluar('store.list("tasks").then(l => l.find(t => t.titulo === "Fila con asignatura desconocida"))')
    comprobar('La fila sin asignatura guarda el nombre que traía', huerfana['asignaturaEnFuente'] == 'Química', str(huerfana))
    fecha_otra = await nav.evaluar('sumarDias(obtenerHoy(), 5)')
    otra = await nav.evaluar(f'store.list("asignaturas").then(l => crearTareaDeFuente("excel", prepararElementosFuente("excel", [{{ asignatura: "Química", titulo: "Otra de química", fecha: "{fecha_otra}" }}], l)[0], obtenerHoy()))')
    await nav.esperar(500)
    await abrir_subpestana_estudios(nav, 'tareas')
    fila = f'[data-formulario="asignar-asignatura"][data-tarea="{huerfana["id"]}"]'
    comprobar('Fila «sin asignatura»: aviso y formulario para asignarla', await nav.se_ve(fila)
              and 'Sin asignatura' in await nav.evaluar(f'document.querySelector(\'{fila}\').closest(".fila-tarea").textContent')
              and 'Guardar «Química» como nombre en Excel' in await nav.texto(fila))
    await nav.evaluar(f'document.querySelector(\'{fila}\').requestSubmit()')
    await nav.esperar(300)
    comprobar('Asignar sin elegir: error y el foco en el desplegable', await nav.se_ve(f'{fila} [data-error="asignatura"]') and await nav.evaluar('document.activeElement.name') == 'asignatura')
    await nav.evaluar(f'(f => {{ f.elements.asignatura.value = "musica"; f.requestSubmit(); }})(document.querySelector(\'{fila}\'))')
    await nav.esperar(700)
    asignadas = await nav.evaluar(f'Promise.all(["{huerfana["id"]}", "{otra["id"]}"].map(id => store.get("tasks", id)))')
    claves = await nav.evaluar(f'{json.dumps([t["titulo"] for t in asignadas])}.map(titulo => calcularClaveFuente("musica", titulo))')
    comprobar('Asignar y guardar el alias: se asignan todas las de ese nombre, con su clave nueva',
              all(t['asignatura'] == 'musica' and t['asignaturaEnFuente'] == 'Química' for t in asignadas)
              and [t['claveFuente'] for t in asignadas] == claves, str(asignadas))
    comprobar('«Química» queda como nombre en el Excel de Sistemas', 'Química' in await nav.evaluar('store.get("asignaturas", "musica").then(a => a.aliasExcel)')
              and 'asignada a 2 tareas' in await nav.texto('#notificacion'), await nav.texto('#notificacion'))
    comprobar('Tras asignar, la fila deja de pedir asignatura', not await nav.se_ve(fila))
    lectura = ultima_lectura_excel + f'\nQuímica\tOtra de química\t{a_dma(fecha_otra)}'
    resumen = await nav.evaluar(f'fuentes.leerExcel({{ texto: {json.dumps(lectura)} }}).then(r => sincronizarFuente("excel", r.filas))')
    comprobar('La siguiente lectura las reconoce: sin duplicados ni «ya no está»', resumen['nuevas'] == 0 and resumen['yaNoEstan'] == 0 and resumen['sinAsignatura'] == 0
              and await nav.evaluar('store.list("tasks").then(l => l.filter(t => t.titulo === "Fila con asignatura desconocida" || t.titulo === "Otra de química").length)') == 2, str(resumen))

    # Sin guardar el alias: solo esa tarea, y su clave no cambia (la siguiente lectura la sigue encontrando)
    rara = await nav.evaluar('store.list("asignaturas").then(l => crearTareaDeFuente("canvas", prepararElementosFuente("canvas", [{ curso: "Curso raro", titulo: "Entrega rara" }], l)[0], obtenerHoy()))')
    alias_canvas = await nav.evaluar('store.get("asignaturas", "matematicas").then(a => a.aliasCanvas)')
    await nav.evaluar(f'asignarAsignaturaDeFuente("{rara["id"]}", "matematicas", false)')
    sin_alias = await nav.evaluar(f'store.get("tasks", "{rara["id"]}")')
    comprobar('Asignar sin guardar el alias: la tarea se asigna, la clave y los alias no cambian',
              sin_alias['asignatura'] == 'matematicas' and sin_alias['claveFuente'] == rara['claveFuente']
              and await nav.evaluar('store.get("asignaturas", "matematicas").then(a => a.aliasCanvas)') == alias_canvas)
    await nav.evaluar(f'borrarTarea("{rara["id"]}")')
    await nav.esperar(400)

    # Un alias que usan tareas no se puede quitar (la siguiente lectura las duplicaría)
    await abrir_subpestana_estudios(nav, 'asignaturas')
    await nav.pulsar('[data-accion="editar-alias"][data-asignatura="musica"]', 500)
    alias_antes = await nav.evaluar('store.get("asignaturas", "musica")')
    sin_quimica = ', '.join(a for a in alias_antes['aliasExcel'] if a != 'Química')
    await nav.evaluar(f'(f => {{ f.elements.aliasExcel.value = {json.dumps(sin_quimica)}; f.requestSubmit(); }})(document.querySelector(\'[data-formulario="alias"]\'))')
    await nav.esperar(500)
    error = await nav.texto('[data-formulario="alias"] [data-error="alias"]')
    comprobar('Quitar un alias que usan tareas: «2 tareas usan este nombre» y no se guarda',
              '2 tareas usan este nombre' in error and 'Química' in error and await nav.evaluar('store.get("asignaturas", "musica")') == alias_antes, error)
    # Uno que no usa ninguna tarea sí se puede quitar
    await nav.evaluar(f'(f => {{ f.elements.aliasExcel.value = {json.dumps(", ".join(alias_antes["aliasExcel"]))}; f.elements.aliasCanvas.value = ""; f.requestSubmit(); }})(document.querySelector(\'[data-formulario="alias"]\'))')
    await nav.esperar(500)
    comprobar('Quitar un alias que no usa ninguna tarea: se guarda', await nav.evaluar('store.get("asignaturas", "musica").then(a => a.aliasCanvas)') == [])
    # Las asignadas «sin guardar alias» no cuentan: nunca dependieron de un alias
    comprobar('La lógica cuenta solo las tareas que dependen del alias',
              await nav.evaluar('store.list("tasks").then(l => buscarAliasEnUso({ id: "musica", nombre: "Música", aliasExcel: [], aliasCanvas: [] }, l)).then(r => r && { alias: r.alias, tareas: r.tareas, lista: r.lista.length })') == {'alias': 'Química', 'tareas': 2, 'lista': 2})
    lectura = ultima_lectura_excel + f'\nQuímica\tOtra de química\t{a_dma(fecha_otra)}'
    resumen = await nav.evaluar(f'fuentes.leerExcel({{ texto: {json.dumps(lectura)} }}).then(r => sincronizarFuente("excel", r.filas))')
    comprobar('Tras el intento, otra lectura sigue sin duplicar', resumen['nuevas'] == 0 and resumen['yaNoEstan'] == 0, str(resumen))
    await nav.evaluar('simularHoy(null)')


async def pegar_filas_agenda(nav, texto):
    """Lee filas de la Agenda desde la pantalla de Estudios (como una persona) y devuelve el aviso."""
    await nav.evaluar('location.hash = "#estudios"')
    await nav.esperar(600)
    await abrir_subpestana_estudios(nav, 'fuentes')
    if not await nav.se_ve('#form-pegar-excel'):
        await nav.pulsar('[data-accion="pegar-excel"]', 400)
    await nav.evaluar(f'(f => {{ f.elements.texto.value = {json.dumps(texto)}; f.requestSubmit(); }})(document.querySelector("#form-pegar-excel"))')
    await nav.esperar(1200)
    return await nav.texto('#notificacion-texto')


async def probar_completar_por_fecha(nav, ultima_lectura_excel):
    """Una fila de la Agenda con fecha anterior a hoy ya ocurrió: su tarea se marca hecha sola, una vez."""
    dia = DIA_AGENDA_EJEMPLO
    ayer, antes_de_ayer, hace_tres_dias, hace_cuatro_dias, dias_antes = await nav.evaluar(f'[-1, -2, -3, -4, -5].map(n => sumarDias("{dia}", n))')
    titulos = {'conocida': 'Conocida que ya pasó', 'hecha': 'Ya hecha a mano', 'octubre': 'Examen del 14 de octubre',
               'hoy': 'Fila con fecha de hoy', 'reabierta': 'Examen reabierto a mano', 'propia': 'Propia que ya pasó',
               'clase': 'De clase que ya pasó', 'canvas': 'Canvas que ya pasó'}

    # Cinco días antes: dos filas aún futuras (pendientes); una de ellas la marcas hecha a mano
    await nav.evaluar(f'simularHoy("{dias_antes}")')
    primera = ultima_lectura_excel + '\n' + '\n'.join([fila_agenda('Matemáticas', titulos['conocida'], antes_de_ayer),
                                                       fila_agenda('Matemáticas', titulos['hecha'], ayer)])
    await pegar_filas_agenda(nav, primera)
    conocida = await tarea_por_titulo(nav, titulos['conocida'])
    comprobar('Fila con fecha futura: entra pendiente', conocida and not conocida['hecha'] and 'autoCompletada' not in conocida, str(conocida))
    hecha_id = (await tarea_por_titulo(nav, titulos['hecha']))['id']
    await nav.evaluar(f'marcarTareaHecha("{hecha_id}", "{dias_antes}")')
    hecha_antes = await nav.evaluar(f'store.get("tasks", "{hecha_id}")')
    await nav.evaluar(f'crearTarea({{ titulo: "{titulos["propia"]}", categoria: "estudios", asignatura: "matematicas", fecha: "{hace_cuatro_dias}" }})')
    await nav.evaluar(f'crearTarea({{ titulo: "{titulos["clase"]}", categoria: "estudios", asignatura: "matematicas", fecha: "{hace_cuatro_dias}", esDeClase: true }})')
    eventos = await nav.evaluar(f'leerCalendarioICS({json.dumps(leer_fichero_ejemplo("canvas-ejemplo.ics"))})')
    eventos.append({'idFuente': 'evento-pasado', 'curso': '02 Música', 'titulo': titulos['canvas'], 'fecha': hace_tres_dias})
    await nav.evaluar(f'simularHoy("{dia}")')
    await nav.evaluar(f'sincronizarFuente("canvas", {json.dumps(eventos)})')
    await nav.evaluar('marcarCambiosVistos()')

    # Hoy: la conocida ya pasó, entran tres filas nuevas (dos pasadas y una de hoy)
    segunda = primera + '\n' + '\n'.join([fila_agenda('Lengua y Literatura', titulos['octubre'], '2026-10-14'),
                                          fila_agenda('Matemáticas', titulos['hoy'], dia),
                                          fila_agenda('Biología', titulos['reabierta'], hace_tres_dias)])
    aviso = await pegar_filas_agenda(nav, segunda)
    comprobar('Aviso de la lectura: solo los exámenes se marcan hechos por su fecha («2 marcadas»)', '1 nuevas' in aviso and '2 marcadas como hechas por su fecha' in aviso, aviso)
    octubre = await tarea_por_titulo(nav, titulos['octubre'])
    comprobar('Fila nueva con fecha pasada: entra hecha, hecha el día de su fecha (a tiempo) y marcada autoCompletada',
              octubre and octubre['hecha'] and octubre['fechaHecha'] == '2026-10-14' and octubre['aTiempo'] is True
              and octubre['autoCompletada'] is True and octubre['origen'] == 'excel', str(octubre))
    conocida = await tarea_por_titulo(nav, titulos['conocida'])
    comprobar('Tarea (no examen) conocida y pendiente cuya fecha ya pasó (Etapa 4): sigue pendiente, sin marcarse sola, por confirmar',
              not conocida['hecha'] and 'autoCompletada' not in conocida and await nav.evaluar(f'estaPorConfirmar({json.dumps(conocida)}, "{dia}")') is True, str(conocida))
    comprobar('Tarea ya hecha: intacta y sin duplicar', await tarea_por_titulo(nav, titulos['hecha']) == hecha_antes
              and await nav.evaluar(f'store.list("tasks").then(l => l.filter(t => t.titulo === "{titulos["hecha"]}").length)') == 1)
    de_hoy = await tarea_por_titulo(nav, titulos['hoy'])
    comprobar('Fila con fecha de hoy: sigue pendiente', not de_hoy['hecha'] and 'autoCompletada' not in de_hoy, str(de_hoy))
    completadas = [octubre['id'], (await tarea_por_titulo(nav, titulos['reabierta']))['id']]
    cambios = await nav.evaluar(f'store.list("cambiosFuentes").then(l => l.filter(c => !c.visto).map(c => c.tareaId))')
    comprobar('Las completadas por su fecha no salen en «Cambios desde la última lectura» (la de hoy sí)',
              not set(completadas) & set(cambios) and de_hoy['id'] in cambios, str(cambios))
    for clave in ('propia', 'clase'):
        tarea = await tarea_por_titulo(nav, titulos[clave])
        comprobar(f'Fecha pasada en una tarea propia{" pendiente de apuntar" if clave == "clase" else ""}: intacta, sigue pendiente',
                  tarea['origen'] == 'mia' and not tarea['hecha'] and 'autoCompletada' not in tarea
                  and bool(tarea.get('pendienteDeApuntar')) == (clave == 'clase'), str(tarea))
    # Desde el 5 nov (Etapa 6c) la regla vale también para Canvas: su propia lectura la dejó hecha por su fecha
    tarea = await tarea_por_titulo(nav, titulos['canvas'])
    comprobar('Fecha pasada en una entrega de Canvas (Etapa 4): su lectura la deja pendiente y por confirmar, no hecha sola',
              tarea['origen'] == 'canvas' and not tarea['hecha'] and 'autoCompletada' not in tarea
              and await nav.evaluar(f'estaPorConfirmar({json.dumps(tarea)}, "{dia}")') is True, str(tarea))

    # En Hoy: la del 14 de octubre ya no sale como vencida
    await nav.evaluar('location.hash = "#hoy/ahora"; 0')
    await nav.esperar(800)
    foco = await nav.evaluar('document.querySelector("[aria-labelledby=titulo-foco]")?.textContent || ""')
    para_hoy = await nav.evaluar('document.querySelector("[aria-labelledby=titulo-para-hoy]")?.textContent || ""')
    por_confirmar = await texto_de(nav, '[aria-labelledby=titulo-por-confirmar]')
    await nav.evaluar('location.hash = "#hoy/proximas"; 0')
    await nav.esperar(600)
    proximas = await nav.evaluar('document.querySelector("[aria-labelledby=titulo-proximos]")?.textContent || ""')
    comprobar('La del 14 de octubre no sale en «Foco de hoy» ni en «Para hoy» (nada elegido)', titulos['octubre'] not in foco and titulos['octubre'] not in para_hoy
              and titulos['conocida'] not in para_hoy, f'foco: {foco[:80]} · para hoy: {para_hoy[:200]}')
    comprobar('La del 14 de octubre ya no sale en «Foco de hoy» ni en «Próximas tareas»', titulos['octubre'] not in foco and titulos['octubre'] not in proximas
              and titulos['conocida'] not in proximas and titulos['hoy'] in proximas, f'foco: {foco[:80]} · próximas: {proximas[:200]}')
    comprobar('Ni la propone el foco', await nav.evaluar(f'store.list("tasks").then(l => calcularFocoPropuesto(l)?.id)') not in completadas)
    comprobar('La tarea pasada que no es examen sale en la tarjeta «Por confirmar» de Hoy', titulos['conocida'] in por_confirmar and titulos['octubre'] not in por_confirmar, por_confirmar[:200])

    # Reabrir y volver a leer: sigue pendiente
    await nav.evaluar(f'deshacerTareaHecha({{ tareaId: "{completadas[1]}", copiaHechaId: null, fechaAnterior: null }})')
    aviso = await pegar_filas_agenda(nav, segunda)
    reabierta = await nav.evaluar(f'store.get("tasks", "{completadas[1]}")')
    comprobar('Reabierta por el usuario: la siguiente lectura no la vuelve a completar',
              not reabierta['hecha'] and reabierta.get('autoCompletada') is True and aviso.startswith('Excel:') and 'marcada' not in aviso, f'{reabierta} · {aviso}')

    # Limpieza: fuera las tareas y los cambios de esta prueba
    ids = await nav.evaluar(f'store.list("tasks").then(l => l.filter(t => {json.dumps(list(titulos.values()))}.includes(t.titulo)).map(t => t.id))')
    await nav.evaluar(f'Promise.all({json.dumps(ids)}.map(id => store.remove("tasks", id)))'
                      f'.then(() => store.list("cambiosFuentes")).then(l => Promise.all(l.filter(c => {json.dumps(ids)}.includes(c.tareaId)).map(c => store.remove("cambiosFuentes", c.id))))')
    await nav.evaluar('simularHoy(null); document.querySelector("#notificacion").hidden = true')
    await nav.esperar(400)


async def enviar_formulario_asignatura(nav, asignatura_id, valores):
    """Rellena el formulario de una asignatura de Ajustes (nueva o existente) con los valores dados y lo envía."""
    asignaciones = ' '.join(f'f.elements.{campo}.value = {json.dumps(valor)};' for campo, valor in valores.items())
    await nav.evaluar(f'''(f => {{ {asignaciones} f.requestSubmit(); }})(document.querySelector('[data-formulario="asignatura"][data-asignatura="{asignatura_id}"]'))''')
    await nav.esperar(700)


def ics_de_canvas(eventos):
    """Devuelve un .ics de Canvas inventado con esos eventos [(uid, título, fecha AAAA-MM-DD)], de día completo."""
    lineas = ['BEGIN:VCALENDAR']
    for uid, titulo, fecha in eventos:
        lineas += ['BEGIN:VEVENT', f'UID:{uid}', f'SUMMARY:{titulo} [Curso inventado de pruebas]',
                   f'DTSTART;VALUE=DATE:{fecha.replace("-", "")}', 'END:VEVENT']
    return '\n'.join(lineas + ['END:VCALENDAR'])


async def probar_canvas_pasadas_hechas(nav, ultima_lectura_excel):
    """Un examen de Canvas con fecha límite anterior a hoy pasa a hecho solo (una entrega no: queda por confirmar, Etapa 4),
    en CADA lectura (no solo en la primera), como las filas pasadas de la Agenda: autoCompletada, fechaHecha = su fecha, sin «Cambios», y si la
    reabres no se vuelve a completar."""
    dia = DIA_AGENDA_EJEMPLO
    copia = await guardar_colecciones(nav)
    sync_antes = await nav.evaluar('leerAjustes().then(a => a.ultimaSyncCanvas ?? null)')
    hace_dos, ayer, dentro_de_tres, hace_cinco = (dia_mas(dia, n) for n in (-2, -1, 3, -5))
    titulos = {'a': 'Examen inventado que vence', 'b': 'Entrega inventada futura', 'c': 'Entrega inventada nueva y pasada', 'd': 'Entrega inventada de hoy',
               'e': 'Entrega inventada conocida que vence'}
    leer = lambda eventos: nav.evaluar(f'leerYSincronizar(FUENTE_CANVAS, {{ texto: {json.dumps(ics_de_canvas(eventos), ensure_ascii=False)} }})')
    por_titulo = lambda titulo: nav.evaluar(f'store.list("tasks").then(l => l.find(t => t.origen === "canvas" && t.titulo === {json.dumps(titulo)}) || null)')

    # Una lectura que no es la primera (ya hay ultimaSyncCanvas): cinco días antes, las dos entregas aún no han vencido
    await nav.evaluar(f'guardarAjuste({{ ultimaSyncCanvas: "{hace_cinco}T09:00:00.000Z" }}).then(() => simularHoy("{hace_cinco}"))')
    await leer([('ev-a', titulos['a'], hace_dos), ('ev-b', titulos['b'], dentro_de_tres), ('ev-e', titulos['e'], hace_dos)])
    a = await por_titulo(titulos['a']) or {}
    comprobar('Canvas pasadas: antes de su fecha límite la entrega está pendiente', a.get('hecha') is False and 'autoCompletada' not in a, str(a)[:200])

    # Hoy: la conocida ya venció, llega una nueva ya vencida y otra con fecha de hoy
    await nav.evaluar(f'simularHoy("{dia}")')
    resumen = await leer([('ev-a', titulos['a'], hace_dos), ('ev-b', titulos['b'], dentro_de_tres),
                          ('ev-c', titulos['c'], ayer), ('ev-d', titulos['d'], dia), ('ev-e', titulos['e'], hace_dos)]) or {}
    a, b, c, d, e = [await por_titulo(titulos[k]) or {} for k in 'abcde']
    comprobar('Canvas pasadas: un examen conocido cuya fecha límite ya pasó pasa a hecha (autoCompletada, fechaHecha = su fecha)',
              a.get('hecha') is True and a.get('autoCompletada') is True and a.get('fechaHecha') == hace_dos and a.get('aTiempo') is True, str(a)[:300])
    comprobar('Canvas pasadas (Etapa 4): una entrega, nueva o conocida, ya vencida se queda pendiente y por confirmar, no hecha sola',
              all(x.get('hecha') is False and 'autoCompletada' not in x for x in (c, e)) and resumen.get('primeraLectura') is False
              and await nav.evaluar(f'estaPorConfirmar({json.dumps(c)}, "{dia}") && estaPorConfirmar({json.dumps(e)}, "{dia}")') is True, str(c)[:300])
    comprobar('Canvas pasadas: las de hoy y las futuras siguen pendientes', b.get('hecha') is False and d.get('hecha') is False
              and 'autoCompletada' not in b and 'autoCompletada' not in d)
    # Solo los cambios de la lectura de hoy (la «que vence» entró como nueva cinco días antes, cuando aún no había vencido)
    cambios = await nav.evaluar(f'store.list("cambiosFuentes").then(l => l.filter(c => !c.visto && c.fecha === "{dia}").map(c => c.tareaId))')
    comprobar('Canvas pasadas: las completadas por su fecha no salen en «Cambios desde la última lectura» (la nueva por confirmar y la de hoy sí)',
              a.get('id') not in cambios and c.get('id') in cambios and d.get('id') in cambios, str(cambios))
    comprobar('Canvas pasadas: el resumen cuenta solo las marcadas como hechas por su fecha (el examen)', resumen.get('completadasPorFecha') == 1, str(resumen))

    # Si la reabres, la siguiente lectura no la vuelve a completar
    await nav.evaluar(f'store.get("tasks", "{a.get("id")}").then(t => store.set("tasks", t.id, {{ ...t, hecha: false, fechaHecha: null, aTiempo: null }}))')
    await leer([('ev-a', titulos['a'], hace_dos), ('ev-b', titulos['b'], dentro_de_tres), ('ev-c', titulos['c'], ayer), ('ev-d', titulos['d'], dia), ('ev-e', titulos['e'], hace_dos)])
    a = await por_titulo(titulos['a']) or {}
    comprobar('Canvas pasadas: reabierta a mano, la siguiente lectura no la vuelve a completar', a.get('hecha') is False and a.get('autoCompletada') is True, str(a)[:200])

    await restaurar_colecciones(nav, copia)
    await nav.evaluar(f'guardarAjuste({{ ultimaSyncCanvas: {json.dumps(sync_antes)} }}).then(() => simularHoy(null))')
    await nav.esperar(400)

async def probar_gestion_asignaturas(nav, ultima_lectura_excel):
    """Arreglo 1: crear, editar y quitar asignaturas en Ajustes › Estudios sin romper ni duplicar tareas."""
    await nav.evaluar(f'simularHoy("{DIA_AGENDA_EJEMPLO}")')
    copia = await guardar_colecciones(nav)
    titulo = 'Test Tema 2.1 Final'
    await leer_agenda(nav, ultima_lectura_excel)
    await nav.evaluar('location.hash = "#ajustes/estudios"')
    await nav.esperar(700)
    comprobar('Ajustes › Estudios: tarjeta «Asignaturas» con una fila por asignatura, «Editar» y «Quitar»',
              await nav.se_ve('#titulo-asignaturas-ajustes')
              and await nav.evaluar('document.querySelectorAll(".fila-asignatura-ajustes").length') == await nav.evaluar('store.list("asignaturas").then(l => l.length)')
              and await nav.se_ve('[data-accion="editar-asignatura"][data-asignatura="matematicas"]')
              and await nav.se_ve('[data-accion="quitar-asignatura"][data-asignatura="matematicas"]'))

    # Un nombre que ya es de otra asignatura no se puede usar
    await nav.pulsar('[data-accion="nueva-asignatura"]', 500)
    comprobar('«+ Añadir asignatura»: formulario con el foco en el nombre', await nav.evaluar('document.activeElement.id') == 'asignatura-nombre-nueva')
    await enviar_formulario_asignatura(nav, 'nueva', {'nombre': 'Marcas', 'aliasExcel': 'LYL'})
    error = await nav.texto('[data-formulario="asignatura"] [data-error="asignatura"]')
    comprobar('Crear con un nombre de otra asignatura: error y no se crea', 'LYL' in error and 'Lengua y Literatura' in error
              and await nav.evaluar('store.list("asignaturas").then(l => l.length)') == len(copia[1]), error)
    await enviar_formulario_asignatura(nav, 'nueva', {'nombre': '  ', 'aliasExcel': ''})
    comprobar('Crear sin nombre: error', 'Escribe el nombre' in await nav.texto('[data-formulario="asignatura"] [data-error="asignatura"]'))
    await nav.pulsar('[data-accion="cancelar-asignatura"]', 400)

    # La base real estaba vacía: sin asignaturas, el desplegable «Asignar» no tenía nada que elegir
    await nav.evaluar('store.list("asignaturas").then(l => Promise.all(l.map(a => quitarAsignatura(a.id))))')
    await nav.esperar(500)
    test = await tarea_por_titulo(nav, titulo)
    comprobar('Sin asignaturas: la tarea queda sin asignatura y con su nombre del Excel', 'asignatura' not in test and test['asignaturaEnFuente'] == 'Matemáticas', str(test))
    resumen = await leer_agenda(nav, ultima_lectura_excel)
    comprobar('Sin asignaturas: la siguiente lectura no duplica nada', resumen['nuevas'] == 0 and resumen['yaNoEstan'] == 0
              and await contar_por_titulo(nav, titulo) == 1, str(resumen))

    # Crear «Matemáticas» desde Ajustes: se asignan solas las tareas que ya la nombran
    await nav.evaluar('location.hash = "#ajustes/estudios"')
    await nav.esperar(600)
    comprobar('Sin asignaturas: la tarjeta lo dice', 'Aún no hay asignaturas' in await nav.texto('[aria-labelledby=titulo-asignaturas-ajustes]'))
    a_matematicas = await nav.evaluar('store.list("tasks").then(l => l.filter(t => !t.asignatura && t.asignaturaEnFuente === "Matemáticas").map(t => t.id).sort())')
    await nav.pulsar('[data-accion="nueva-asignatura"]', 500)
    await enviar_formulario_asignatura(nav, 'nueva', {'nombre': 'Matemáticas', 'nombreCompleto': '04 Matemáticas', 'aliasExcel': 'Matemáticas, PROG', 'aliasCanvas': '04 Matemáticas'})
    creada = await nav.evaluar('store.list("asignaturas").then(l => l.find(a => a.nombre === "Matemáticas") || null)')
    comprobar('Crear: se guarda con sus nombres limpios', creada and creada['nombreCompleto'] == '04 Matemáticas'
              and creada['aliasExcel'] == ['Matemáticas', 'PROG'] and creada['aliasCanvas'] == ['04 Matemáticas'], str(creada))
    asignadas = await nav.evaluar(f'store.list("tasks").then(l => l.filter(t => t.asignatura === {json.dumps(creada["id"])}).map(t => t.id).sort())')
    comprobar('Crear: las tareas con asignaturaEnFuente «Matemáticas» se asignan solas', len(a_matematicas) > 1 and asignadas == a_matematicas, f'{asignadas} ≠ {a_matematicas}')
    comprobar('Crear: el aviso dice cuántas se asignaron', f'asignadas {len(a_matematicas)} tareas' in await nav.texto('#notificacion-texto'), await nav.texto('#notificacion-texto'))
    comprobar('Crear: el foco vuelve a su «Editar»', await nav.evaluar('document.activeElement.dataset.claveFoco') == f'editar-asignatura-{creada["id"]}')
    test = await tarea_por_titulo(nav, titulo)
    comprobar('Crear: la tarea asignada lleva la clave nueva', test['claveFuente'] == await nav.evaluar(f'calcularClaveFuente({json.dumps(creada["id"])}, {json.dumps(titulo)})'))
    resumen = await leer_agenda(nav, ultima_lectura_excel)
    comprobar('Tras crear: la siguiente lectura las reconoce sin duplicar', resumen['nuevas'] == 0 and resumen['yaNoEstan'] == 0
              and await contar_por_titulo(nav, titulo) == 1, str(resumen))

    # El desplegable «Asignar» de las que siguen sin asignatura ya tiene opciones
    await nav.evaluar('location.hash = "#estudios"')
    await nav.esperar(700)
    await abrir_subpestana_estudios(nav, 'tareas')
    opciones = await nav.evaluar('[...(document.querySelector(\'[data-formulario="asignar-asignatura"] select\')?.options || [])].map(o => o.textContent)')
    comprobar('«Asignar asignatura»: el desplegable ya tiene opciones', 'Matemáticas' in opciones, str(opciones))
    comprobar('La tarea asignada ya no pide asignatura', not await nav.se_ve(f'[data-formulario="asignar-asignatura"][data-tarea="{test["id"]}"]'))

    # Editar: renombrar conserva las tareas; quitar el nombre que usan, no
    await nav.evaluar('location.hash = "#ajustes/estudios"')
    await nav.esperar(600)
    await nav.pulsar(f'[data-accion="editar-asignatura"][data-asignatura="{creada["id"]}"]', 500)
    comprobar('«Editar»: formulario con sus valores y el foco en el nombre', await nav.evaluar('document.activeElement.id') == f'asignatura-nombre-{creada["id"]}'
              and await nav.evaluar(f'document.querySelector("#asignatura-aliasExcel-{creada["id"]}").value') == 'Matemáticas, PROG')
    await enviar_formulario_asignatura(nav, creada['id'], {'nombre': 'Progra'})
    comprobar('Editar el nombre: se guarda y las tareas siguen en ella', await nav.evaluar(f'store.get("asignaturas", {json.dumps(creada["id"])}).then(a => a.nombre)') == 'Progra'
              and await nav.evaluar(f'store.list("tasks").then(l => l.filter(t => t.asignatura === {json.dumps(creada["id"])}).length)') == len(a_matematicas))
    await nav.pulsar(f'[data-accion="editar-asignatura"][data-asignatura="{creada["id"]}"]', 500)
    await enviar_formulario_asignatura(nav, creada['id'], {'aliasExcel': 'PROG'})
    error = await nav.texto('[data-formulario="asignatura"] [data-error="asignatura"]')
    comprobar('Editar quitando el nombre que usan sus tareas: error y no se guarda', 'Matemáticas' in error and 'tareas usan' in error
              and await nav.evaluar(f'store.get("asignaturas", {json.dumps(creada["id"])}).then(a => a.aliasExcel)') == ['Matemáticas', 'PROG'], error)
    await nav.pulsar('[data-accion="cancelar-asignatura"]', 400)

    # Quitar con tareas: pregunta y las deja sin asignatura, con su nombre del Excel
    await guardar_nota_de_prueba(nav, test['id'])
    await nav.pulsar(f'[data-accion="quitar-asignatura"][data-asignatura="{creada["id"]}"]', 500)
    texto_dialogo = await nav.texto('#dialogo-texto')
    comprobar('Quitar con tareas: pregunta antes y dice cuántas', await dialogo_abierto(nav) and f'{len(a_matematicas)} tareas' in texto_dialogo and 'sin asignatura' in texto_dialogo, texto_dialogo)
    await nav.pulsar_opcion_dialogo(-1)
    comprobar('Quitar y cancelar: no se quita', await nav.evaluar(f'store.get("asignaturas", {json.dumps(creada["id"])})') is not None)
    await nav.pulsar(f'[data-accion="quitar-asignatura"][data-asignatura="{creada["id"]}"]', 500)
    await nav.pulsar_opcion_dialogo(0)
    test = await tarea_por_titulo(nav, titulo)
    comprobar('Quitar: la asignatura ya no está', await nav.evaluar(f'store.get("asignaturas", {json.dumps(creada["id"])})') is None)
    comprobar('Quitar: sus tareas quedan sin asignatura y con su nombre del Excel', 'asignatura' not in test and test['asignaturaEnFuente'] == 'Matemáticas'
              and await nav.evaluar(f'store.list("tasks").then(l => l.filter(t => {json.dumps(a_matematicas)}.includes(t.id) && !t.asignatura && t.asignaturaEnFuente).length)') == len(a_matematicas), str(test))
    comprobar('Quitar: ninguna nota apunta a la asignatura quitada', await nav.evaluar(f'store.list("notas").then(l => l.filter(n => n.asignaturaId === {json.dumps(creada["id"])}).length)') == 0
              and await nav.evaluar(f'store.list("notas").then(l => l.find(n => n.tareaId === {json.dumps(test["id"])}).asignaturaId)') is None)
    resumen = await leer_agenda(nav, ultima_lectura_excel)
    comprobar('Tras quitar: la siguiente lectura no las duplica ni las da por desaparecidas', resumen['nuevas'] == 0 and resumen['yaNoEstan'] == 0
              and await contar_por_titulo(nav, titulo) == 1, str(resumen))

    await restaurar_colecciones(nav, copia)
    await nav.evaluar('simularHoy(null); document.querySelector("#notificacion").hidden = true')
    await nav.esperar(400)


async def probar_etiqueta_fuente(nav, ultima_lectura_excel):
    """Arreglo 2: sin asignatura, las listas y tarjetas enseñan el nombre que trae de la fuente (sin guardarlo como asignatura)."""
    await nav.evaluar(f'simularHoy("{DIA_AGENDA_EJEMPLO}")')
    copia = await guardar_colecciones(nav)
    titulo = 'Test Tema 2.1 Final'
    await leer_agenda(nav, ultima_lectura_excel)
    await nav.evaluar('quitarAsignatura("matematicas")')
    await nav.evaluar('estadoEstudios.filtroTareas = FILTRO_ESTUDIOS_INICIAL; estadoEstudios.asignatura = null; location.hash = "#estudios"')
    await nav.esperar(800)
    await abrir_subpestana_estudios(nav, 'tareas')
    test = await tarea_por_titulo(nav, titulo)
    fila = await nav.evaluar(f'''(() => {{ const fila = [...document.querySelectorAll("[data-lista=tareas-estudios] .fila-tarea")]
        .find(f => f.querySelector(".fila-tarea-titulo")?.textContent === {json.dumps(titulo)});
        return fila ? {{ chips: [...fila.querySelectorAll(".chip")].map(c => c.textContent), texto: fila.textContent }} : null; }})()''')
    comprobar('Lista de Estudios: la tarea sin asignatura lleva la etiqueta «Matemáticas» del Excel', fila and 'Matemáticas' in fila['chips'], str(fila))
    comprobar('…y sigue avisando «Sin asignatura» con su formulario para asignarla', fila and 'Sin asignatura' in fila['texto']
              and await nav.se_ve(f'[data-formulario="asignar-asignatura"][data-tarea="{test["id"]}"]'))
    comprobar('La asignatura guardada no cambia: sigue sin asignatura', 'asignatura' not in test and test['asignaturaEnFuente'] == 'Matemáticas', str(test))
    await abrir_subpestana_estudios(nav, 'semana')
    comprobar('«Próximos días» y «Exámenes»: «Matemáticas · Test Tema 2.1 Final»',
              f'Matemáticas · {titulo}' in await nav.texto('[aria-labelledby=titulo-proximos-estudios]')
              and f'Matemáticas · {titulo}' in await nav.texto('[aria-labelledby=titulo-examenes]'))
    await abrir_subpestana_estudios(nav, 'tareas')
    propia = await nav.evaluar('crearTarea({ titulo: "Propia sin asignatura", categoria: "estudios" })')
    await nav.esperar(500)
    chips = await nav.evaluar(f'[...document.querySelector(\'[data-tarea-id="{propia["id"]}"]\').closest(".fila-tarea").querySelectorAll(".chip")].map(c => c.textContent)')
    comprobar('Una tarea tuya sin asignatura no lleva etiqueta de asignatura', chips == ['Mía'], str(chips))
    await restaurar_colecciones(nav, copia)
    await nav.evaluar('estadoEstudios.filtroTareas = FILTRO_ESTUDIOS_INICIAL; simularHoy(null)')
    await nav.esperar(400)


def practica_leida(asignatura, codigo, fecha, texto='', corregida=False):
    """Una práctica como la devuelve fuentes.leerPracticas()."""
    return {'asignatura': asignatura, 'codigo': codigo, 'titulo': f'Práctica {codigo}', 'fecha': fecha, 'texto': texto,
            'hecha': texto == 'La he terminado', 'corregida': corregida}


async def sincronizar_practicas(nav, leidas, dia):
    """Sincroniza esas prácticas como si se leyeran ese día; devuelve el resumen (o { error } con el código anterior)."""
    return await nav.evaluar(f'''(async () => {{ try {{ return await sincronizarPracticas({json.dumps(leidas)}, "{dia}"); }}
        catch (e) {{ return {{ error: String(e) }}; }} }})()''')


async def practicas_por_codigo(nav):
    """Devuelve las tareas que son prácticas, por «asignatura código» («matematicas 01_01_02»)."""
    lista = await nav.evaluar('store.list("tasks").then(l => l.filter(t => t.hojaOrigen === "practicas"))') or []
    return {f"{t.get('asignatura')} {t.get('codigoPractica')}": t for t in lista}


async def cambios_de_practicas(nav):
    return await nav.evaluar('store.list("cambiosFuentes").then(l => l.filter(c => c.hoja === "practicas").map(c => c.tipo + " " + c.titulo).sort())') or []


async def probar_sincronizar_practicas(nav, ultima_lectura_excel):
    dia = DIA_AGENDA_EJEMPLO
    await nav.evaluar(f'simularHoy("{dia}")')
    copia = await guardar_colecciones(nav)
    await nav.evaluar('guardarAjuste({ ultimaLecturaPracticas: null, avisoPracticas: null })')
    LM, PR = 'Lengua y Literatura', 'Matemáticas'
    leidas = [
        practica_leida(LM, '01_01_01', dia_mas(dia, -20), 'La he terminado', corregida=True),
        practica_leida(LM, '01_01_02', dia_mas(dia, 7), 'La estoy terminando'),
        practica_leida(LM, '01_02_01', dia_mas(dia, 9), 'No he empezado'),
        practica_leida(PR, '01_01_01', dia_mas(dia, -5), 'No he empezado'),
        practica_leida(PR, '01_01_02', dia_mas(dia, 3), 'La he terminado'),
        practica_leida(PR, '01_01_03', dia_mas(dia, 10)),
    ]

    # Carga inicial
    resumen = await sincronizar_practicas(nav, leidas, dia) or {}
    p = await practicas_por_codigo(nav)
    lm1, lm2, pr1, pr2, pr3 = (p.get(k, {}) for k in ('lengua 01_01_01', 'lengua 01_01_02', 'matematicas 01_01_01', 'matematicas 01_01_02', 'matematicas 01_01_03'))
    comprobar('Prácticas · carga inicial: una tarea de Estudios del Excel por práctica, marcada como práctica',
              resumen.get('primeraLectura') is True and resumen.get('importadas') == 6 and len(p) == 6
              and all(t.get('origen') == 'excel' and t.get('categoria') == 'estudios' for t in p.values()), json.dumps(resumen, ensure_ascii=False))
    comprobar('Prácticas · nueva terminada: hecha; en la carga inicial, con su fecha y a tiempo', lm1.get('hecha') is True
              and lm1.get('fechaHecha') == dia_mas(dia, -20) and lm1.get('aTiempo') is True and not lm1.get('progreso'), json.dumps(lm1, ensure_ascii=False))
    comprobar('Prácticas · nueva terminada con fecha futura: hecha hoy, no en el futuro', pr2.get('hecha') is True and pr2.get('fechaHecha') == dia and pr2.get('aTiempo') is True)
    comprobar('Prácticas · nueva sin terminar: pendiente, con el texto de la celda como progreso', lm2.get('hecha') is False and lm2.get('progreso') == 'La estoy terminando')
    comprobar('Prácticas · nueva con fecha pasada y sin terminar: pendiente (vencida), no se completa sola',
              pr1.get('hecha') is False and pr1.get('fecha') == dia_mas(dia, -5) and not pr1.get('autoCompletada'))
    comprobar('Prácticas · celda vacía: pendiente sin progreso', pr3.get('hecha') is False and 'progreso' not in pr3)
    comprobar('Prácticas · guarda lo que decía el Excel (estadoEnExcel) y «corregida» como sí/no',
              lm1.get('estadoEnExcel') == {'hecha': True, 'texto': 'La he terminado', 'corregida': True} and lm1.get('corregida') is True and lm2.get('corregida') is False)
    comprobar('Prácticas · la carga inicial no apunta cambios', await cambios_de_practicas(nav) == [])

    # Antes de la segunda lectura: marcas en el panel
    await nav.evaluar(f'marcarTareaHecha("{pr1.get("id")}", "{dia}")')           # El Excel sigue «No he empezado»
    await nav.evaluar(f'descartarTarea("{p.get("lengua 01_02_01", {}).get("id")}")')
    lm1_antes = await nav.evaluar(f'store.get("tasks", "{lm1.get("id")}")')
    segunda = [
        practica_leida(LM, '01_01_02', dia_mas(dia, 7), 'La he terminado'),           # Pendiente → terminada en el Excel
        practica_leida(LM, '01_02_01', dia_mas(dia, 9), 'La he terminado'),           # Descartada
        practica_leida(PR, '01_01_01', dia_mas(dia, -5), 'No he empezado'),           # Sin cambios en el Excel
        practica_leida(PR, '01_01_02', dia_mas(dia, 3), 'Necesito ayuda'),            # Terminada → sin terminar en el Excel
        practica_leida(PR, '01_01_03', dia_mas(dia, 12), '', corregida=True),         # Otra fecha y corregida
    ]                                                                                 # LM 01_01_01 desaparece
    resumen = await sincronizar_practicas(nav, segunda, dia_mas(dia, 1)) or {}
    p = await practicas_por_codigo(nav)
    lm2, pr1, pr2, pr3 = (p.get(k, {}) for k in ('lengua 01_01_02', 'matematicas 01_01_01', 'matematicas 01_01_02', 'matematicas 01_01_03'))
    comprobar('Prácticas · el Excel cambia de pendiente a terminada: gana el Excel, hecha el día de la lectura',
              lm2.get('hecha') is True and lm2.get('fechaHecha') == dia_mas(dia, 1) and 'progreso' not in lm2, json.dumps(lm2, ensure_ascii=False))
    comprobar('Prácticas · el Excel cambia de terminada a sin terminar: gana el Excel, vuelve a pendiente con su progreso',
              pr2.get('hecha') is False and 'fechaHecha' not in pr2 and pr2.get('progreso') == 'Necesito ayuda', json.dumps(pr2, ensure_ascii=False))
    comprobar('Prácticas · sin cambios en el Excel: se queda tu marca (hecha aunque el Excel diga «No he empezado»)',
              pr1.get('hecha') is True and pr1.get('estadoEnExcel', {}).get('hecha') is False)
    comprobar('Prácticas · corregida: de vacía a con nombre pasa a sí (sin guardar quién)', pr3.get('corregida') is True
              and pr3.get('estadoEnExcel', {}).get('corregida') is True and pr3.get('fecha') == dia_mas(dia, 12))
    comprobar('Prácticas · una práctica que desaparece del Excel queda tal como estaba',
              await nav.evaluar(f'store.get("tasks", "{lm1.get("id")}")') == lm1_antes and lm1_antes is not None)
    descartadas = await nav.evaluar('store.list("tasks").then(l => l.filter(t => t.hojaOrigen === "practicas" && t.codigoPractica === "01_02_01"))') or []
    comprobar('Prácticas · una descartada no se vuelve a crear ni se toca', len(descartadas) == 1 and descartadas[0].get('descartada') is True
              and descartadas[0].get('hecha') is False, json.dumps(descartadas, ensure_ascii=False))
    comprobar('Prácticas · resumen: nuevas, cambiadas y corregidas', resumen.get('nuevas') == 0 and resumen.get('cambiadas') == 3 and resumen.get('corregidas') == 1
              and await nav.evaluar(f'describirResumenPracticas({json.dumps(resumen)})') == 'Prácticas: 0 nuevas, 3 cambiadas, 1 corregidas.', json.dumps(resumen, ensure_ascii=False))
    comprobar('Prácticas · «Cambios desde la última lectura»: terminada o sin terminar en el Excel, fecha cambiada y corregida',
              await cambios_de_practicas(nav) == sorted(['hecha-en-excel Práctica 01_01_02', 'pendiente-en-excel Práctica 01_01_02', 'fecha-cambiada Práctica 01_01_03', 'corregida Práctica 01_01_03']),
              str(await cambios_de_practicas(nav)))

    # Revisión de la versión 14: cada cambio guarda también el estado anterior (el texto de la celda de tu fila)
    detalles = {c['tipo'] + ' ' + c['titulo']: c.get('detalle') for c in await nav.evaluar('store.list("cambiosFuentes").then(l => l.filter(c => c.hoja === "practicas"))') or []}
    comprobar('Cambios · «Terminada» y «Sin terminar en el Excel» guardan el estado anterior y el nuevo (texto de tu celda, nada de otras filas)',
              detalles.get('hecha-en-excel Práctica 01_01_02', {}).get('estadoAntes') == 'La estoy terminando'
              and detalles.get('hecha-en-excel Práctica 01_01_02', {}).get('estadoDespues') == 'La he terminado'
              and detalles.get('pendiente-en-excel Práctica 01_01_02', {}).get('estadoAntes') == 'La he terminado'
              and detalles.get('pendiente-en-excel Práctica 01_01_02', {}).get('estadoDespues') == 'Necesito ayuda', json.dumps(detalles, ensure_ascii=False))

    # Tercera lectura: la reabres en el panel y el Excel no cambia (sigue terminada): se queda pendiente
    await nav.evaluar(f'deshacerTareaHecha({{ tareaId: "{lm2.get("id")}", copiaHechaId: null, fechaAnterior: null }})')
    tercera = segunda[:1] + [practica_leida(PR, '01_01_04', dia_mas(dia, 14), 'No he empezado'),
                             practica_leida(PR, '01_01_01', dia_mas(dia, -5), 'La estoy haciendo')]   # Sigue sin terminar, otro texto
    resumen = await sincronizar_practicas(nav, tercera, dia_mas(dia, 2)) or {}
    lm2 = (await practicas_por_codigo(nav)).get('lengua 01_01_02', {})
    comprobar('Prácticas · la reabres y el Excel no cambia: se queda pendiente', lm2.get('hecha') is False and lm2.get('estadoEnExcel', {}).get('hecha') is True)
    comprobar('Prácticas · una nueva después de la carga inicial cuenta y se apunta como «Práctica nueva»', resumen.get('nuevas') == 1
              and 'nueva Práctica 01_01_04' in await cambios_de_practicas(nav))
    # «Estado cambiado»: sigue sin terminar, pero la celda dice otra cosa
    cambio_estado = [c for c in await nav.evaluar('store.list("cambiosFuentes").then(l => l.filter(c => c.tipo === "estado-cambiado"))') or []]
    comprobar('Cambios · un cambio de estado dentro de «sin terminar» se apunta como «Estado cambiado», con el anterior y el nuevo',
              len(cambio_estado) == 1 and cambio_estado[0].get('titulo') == 'Práctica 01_01_01' and cambio_estado[0].get('hoja') == 'practicas'
              and cambio_estado[0].get('detalle', {}).get('estadoAntes') == 'No he empezado' and cambio_estado[0].get('detalle', {}).get('estadoDespues') == 'La estoy haciendo'
              and resumen.get('cambiadas') == 1, json.dumps([cambio_estado, resumen], ensure_ascii=False))
    lineas = await evaluar_o_nada(nav, '''store.list("cambiosFuentes").then(l => l.map(c => {
        const d = document.createElement("ul"); d.innerHTML = htmlCambioFuente(c, [], []); return c.tipo + "|" + d.textContent.replace(/\\s+/g, " ").trim(); }))''') or []
    texto = ' || '.join(lineas)
    comprobar('Cambios · se ven el antes y el después: «Estado: La estoy terminando → La he terminado», «Estado: No he empezado → La estoy haciendo», «Revisión: sin corregir → corregida» y «Fecha: … → …»',
              any(l.startswith('hecha-en-excel|Terminada en el Excel') and 'Estado: La estoy terminando → La he terminado' in l for l in lineas)
              and any(l.startswith('pendiente-en-excel|') and 'Estado: La he terminado → Necesito ayuda' in l for l in lineas)
              and any(l.startswith('estado-cambiado|Estado cambiado') and 'Estado: No he empezado → La estoy haciendo' in l for l in lineas)
              and any(l.startswith('corregida|') and 'Revisión: sin corregir → corregida' in l for l in lineas)
              and any(l.startswith('fecha-cambiada|') and re.search(r'Fecha: \w+ \d+ \w+ → \w+ \d+ \w+', l) for l in lineas), texto[:900])
    viejo = await evaluar_o_nada(nav, '''(d => (d.innerHTML = htmlCambioFuente({ id: "x", fuente: "excel", tipo: "hecha-en-excel", tareaId: "x", titulo: "Práctica antigua",
        detalle: { despues: "2026-11-20" }, fecha: "2026-11-01", visto: false, hoja: "practicas" }, [], []), d.textContent.replace(/\\s+/g, " ").trim()))(document.createElement("ul"))''') or ''
    comprobar('Cambios · uno apuntado antes (sin estado anterior) se sigue viendo, con su fecha', 'Terminada en el Excel' in viejo and 'Fecha: Vie 20 nov' in viejo, viejo)

    # La Agenda no marca «ya no está» las prácticas ni las cambia. Se guarda una práctica pendiente directamente en el
    # almacén (sin pasar por su lectura): así se comprueba la regla de la Agenda también con el código anterior.
    suelta = {'id': 'practica-suelta-prueba', 'titulo': 'Práctica 09_09_09', 'categoria': 'estudios', 'origen': 'excel', 'hojaOrigen': 'practicas',
              'tipo': 'tarea', 'evaluable': False, 'hecha': False, 'pendienteDeApuntar': False, 'asignatura': 'matematicas',
              'claveFuente': 'matematicas|09_09_09', 'codigoPractica': '09_09_09', 'fecha': dia_mas(dia, 20), 'creada': dia}
    await nav.evaluar(f'store.set("tasks", "{suelta["id"]}", {json.dumps(suelta)})')
    antes = await practicas_por_codigo(nav)
    await leer_agenda(nav, ultima_lectura_excel)
    despues = await practicas_por_codigo(nav)
    comprobar('Prácticas · leer la Agenda no marca «ya no está» las prácticas ni las cambia', despues == antes
              and 'matematicas 09_09_09' in despues and not any(t.get('yaNoEstaEnFuente') for t in despues.values()))
    eliminadas = await nav.evaluar('store.list("cambiosFuentes").then(l => l.filter(c => c.tipo === "eliminada" && c.titulo.startsWith("Práctica")).length)')
    comprobar('Prácticas · ni apunta «Fila eliminada» por ellas', eliminadas == 0, str(eliminadas))

    await restaurar_colecciones(nav, copia)
    await nav.evaluar('guardarAjuste({ ultimaLecturaPracticas: null, avisoPracticas: null }).then(() => simularHoy(null))')


# ---------------------------------------------------------------------------
# Prácticas y Agenda (DISENO_FUENTES_FECHAS_Y_PRACTICAS.md, sección 6)
# ---------------------------------------------------------------------------

async def sincronizar_practicas_con_agenda(nav, leidas, dia, filas_agenda):
    """Sincroniza las prácticas con las filas de la Agenda de esa lectura (None = no se pudo leer la Agenda)."""
    return await nav.evaluar(f'''(async () => {{ try {{ return await sincronizarPracticas({json.dumps(leidas)}, "{dia}", {json.dumps(filas_agenda)}); }}
        catch (e) {{ return {{ error: String(e) }}; }} }})()''')


async def probar_practicas_agenda(nav, ultima_lectura_excel):
    dia = DIA_AGENDA_EJEMPLO
    await nav.evaluar(f'simularHoy("{dia}")')
    copia = await guardar_colecciones(nav)
    await nav.evaluar('guardarAjuste({ ultimaLecturaPracticas: null, avisoPracticas: null })')
    LM, PR = 'Lengua y Literatura', 'Matemáticas'
    agenda = [
        {'asignatura': LM, 'titulo': 'Practicas Unidad 01_01_01, 01_01_02, 01_02_01', 'fecha': dia_mas(dia, 5)},
        {'asignatura': PR, 'titulo': 'Entrega del proyecto', 'fecha': dia_mas(dia, 8)},
    ]
    sin_codigo = {**practica_leida(PR, 'x', dia_mas(dia, 8)), 'codigo': None, 'titulo': 'Práctica final'}
    leidas = [
        practica_leida(LM, '01_01_02', dia_mas(dia, 5)),        # Con su código dentro de una fila agrupada: ya figura
        practica_leida(LM, '01_03_01', dia_mas(dia, 6)),        # No figura: por apuntar
        practica_leida(PR, '01_01_05', dia_mas(dia, -3)),       # Pasada: también se propone (arreglo C, 4 nov)
        sin_codigo,                                             # Sin código: misma asignatura y fecha que una fila
        practica_leida(PR, '01_01_06', dia_mas(dia, 12)),       # No figura: por apuntar
    ]
    resumen = await sincronizar_practicas_con_agenda(nav, leidas, dia, agenda) or {}
    p = await practicas_por_codigo(nav)
    por_apuntar = sorted(k for k, t in p.items() if t.get('pendienteEnAgenda'))
    comprobar('Prácticas y Agenda: las que no figuran quedan por apuntar, también las pasadas',
              por_apuntar == ['lengua 01_03_01', 'matematicas 01_01_05', 'matematicas 01_01_06'] and resumen.get('paraApuntar') == 3, f'{por_apuntar} {json.dumps(resumen, ensure_ascii=False)}')
    comprobar('Prácticas y Agenda: con su código dentro de una fila agrupada de la Agenda, no se propone',
              p.get('lengua 01_01_02', {}).get('id') and not p['lengua 01_01_02'].get('pendienteEnAgenda'))
    comprobar('Prácticas y Agenda: sin código, misma asignatura y fecha que una fila = figura',
              p.get('matematicas None', {}).get('id') and not p['matematicas None'].get('pendienteEnAgenda'))

    # En Estudios: «Pendientes de apuntar o actualizar en el Excel», grupo «Hoja Agenda»
    await nav.evaluar('location.hash = "#estudios"')
    await nav.esperar(800)
    await abrir_subpestana_estudios(nav, 'semana')
    grupo = await texto_de(nav, '[aria-labelledby=titulo-pendientes-apuntar]')
    comprobar('Prácticas y Agenda: salen en «Pendientes de apuntar o actualizar en el Excel», en el grupo «Hoja Agenda»',
              'Pendientes de apuntar o actualizar en el Excel' in await texto_de(nav, '#titulo-pendientes-apuntar') and 'Hoja Agenda' in grupo
              and 'Práctica 01_03_01' in grupo and 'Práctica 01_01_06' in grupo and 'Práctica 01_01_02' not in grupo and 'Práctica 01_01_05' in grupo, grupo[:300])
    lm = p.get('lengua 01_03_01', {})
    pr = p.get('matematicas 01_01_06', {})
    await nav.evaluar('window.copiadoEnPrueba = null; copiarAlPortapapeles = async (texto) => { window.copiadoEnPrueba = texto; return true; }; 0')
    await pulsar_si_hay(nav, f'[data-accion="copiar-fila"][data-tarea="{lm.get("id")}"]')
    comprobar('Prácticas y Agenda: «Copiar fila» copia Asignatura, Asunto y Fecha', await nav.evaluar('window.copiadoEnPrueba')
              == f'Lengua y Literatura\tPráctica 01_03_01\t{a_dma(dia_mas(dia, 6))}', str(await nav.evaluar('window.copiadoEnPrueba')))

    # «Ya está en la Agenda con otro nombre»: se recuerda y no se vuelve a preguntar
    await pulsar_si_hay(nav, f'[data-accion="en-agenda-con-otro-nombre"][data-tarea="{lm.get("id")}"]')
    guardada = await nav.evaluar(f'store.get("tasks", "{lm.get("id")}")') or {}
    comprobar('Prácticas y Agenda: «Ya está en la Agenda con otro nombre» la quita y lo recuerda',
              guardada.get('enAgendaConOtroNombre') is True and not guardada.get('pendienteEnAgenda')
              and 'Práctica 01_03_01' not in await texto_de(nav, '[aria-labelledby=titulo-pendientes-apuntar]'))
    await sincronizar_practicas_con_agenda(nav, leidas, dia_mas(dia, 1), agenda)
    guardada = await nav.evaluar(f'store.get("tasks", "{lm.get("id")}")') or {}
    comprobar('Prácticas y Agenda: la siguiente lectura no vuelve a proponerla', guardada.get('enAgendaConOtroNombre') is True and not guardada.get('pendienteEnAgenda'))

    # «Ya la apunté»: en espera hasta que una lectura la encuentre en la Agenda
    await pulsar_si_hay(nav, f'[data-accion="ya-la-apunte"][data-tarea="{pr.get("id")}"]')
    comprobar('Prácticas y Agenda: «Ya la apunté» la deja «Apuntada, en espera»', 'Apuntada, en espera' in await texto_de(nav, '[aria-labelledby=titulo-pendientes-apuntar]')
              and bool((await nav.evaluar(f'store.get("tasks", "{pr.get("id")}")') or {}).get('apuntadaEl')))
    await sincronizar_practicas_con_agenda(nav, leidas, dia_mas(dia, 1), agenda)
    comprobar('Prácticas y Agenda: mientras no está en la Agenda, sigue en espera',
              (await nav.evaluar(f'store.get("tasks", "{pr.get("id")}")') or {}).get('pendienteEnAgenda') is True)
    agenda_con_ella = agenda + [{'asignatura': PR, 'titulo': 'Practica 01_01_06', 'fecha': dia_mas(dia, 12)}]
    await sincronizar_practicas_con_agenda(nav, leidas, dia_mas(dia, 2), agenda_con_ella)
    await nav.esperar(500)
    guardada = await nav.evaluar(f'store.get("tasks", "{pr.get("id")}")') or {}
    comprobar('Prácticas y Agenda: cuando una lectura la encuentra en la Agenda, sale de la lista',
              guardada.get('id') and not guardada.get('pendienteEnAgenda') and not guardada.get('apuntadaEl')
              and 'Práctica 01_01_06' not in await texto_de(nav, '[aria-labelledby=titulo-pendientes-apuntar]'))

    # Sin la Agenda de esa lectura no se puede saber: no se propone
    await sincronizar_practicas_con_agenda(nav, [practica_leida(LM, '02_01_01', dia_mas(dia, 9))], dia_mas(dia, 2), None)
    nueva = (await practicas_por_codigo(nav)).get('lengua 02_01_01', {})
    comprobar('Prácticas y Agenda: si la Agenda no se pudo leer, la práctica nueva se crea pero no se propone', nueva.get('id') and not nueva.get('pendienteEnAgenda'))

    await restaurar_colecciones(nav, copia)
    await nav.evaluar('guardarAjuste({ ultimaLecturaPracticas: null, avisoPracticas: null }).then(() => simularHoy(null))')




# ---------------------------------------------------------------------------
# Prácticas en pantalla: «Corregida», progreso, «Hoja de prácticas» y el estado de la lectura
# ---------------------------------------------------------------------------

async def fila_de_estudios(nav, titulo):
    """Devuelve el texto de la fila de la lista de Estudios con ese título ('' si no está)."""
    return await nav.evaluar(f'''[...document.querySelectorAll("[data-lista=tareas-estudios] .fila-tarea")]
        .map(f => f.textContent).find(t => t.includes({json.dumps(titulo)})) || ""''')


async def probar_practicas_interfaz(nav, ultima_lectura_excel, carpeta):
    dia = DIA_AGENDA_EJEMPLO
    await nav.evaluar(f'simularHoy("{dia}")')
    copia = await guardar_colecciones(nav)
    ajustes_antes = await nav.evaluar('leerAjustes().then(a => ({ nombreExcel: a.nombreExcel || "", nombreAlumnoExcel: a.nombreAlumnoExcel || "" }))')
    await nav.evaluar('guardarAjuste({ ultimaLecturaPracticas: null, avisoPracticas: null })')
    LM, PR = 'Lengua y Literatura', 'Matemáticas'
    await sincronizar_practicas(nav, [
        practica_leida(LM, '01_01_01', dia_mas(dia, -10), 'La he terminado', corregida=True),
        practica_leida(LM, '01_01_03', dia_mas(dia, 4), 'Necesito ayuda', corregida=True),
        practica_leida(PR, '01_01_01', dia_mas(dia, 6), 'La estoy terminando'),
    ], dia)
    p = await practicas_por_codigo(nav)
    lm1, lm3, pr1 = p.get('lengua 01_01_01', {}), p.get('lengua 01_01_03', {}), p.get('matematicas 01_01_01', {})
    await nav.evaluar('location.hash = "#estudios"')
    await nav.esperar(800)
    await abrir_subpestana_estudios(nav, 'tareas')

    fila_lm3, fila_pr1 = await fila_de_estudios(nav, 'Práctica 01_01_03'), await fila_de_estudios(nav, 'Práctica 01_01_01')
    comprobar('Prácticas en pantalla: la fila dice que viene de tus prácticas del Excel', 'Prácticas del Excel' in fila_lm3, fila_lm3)
    comprobar('Prácticas en pantalla: «Corregida» como etiqueta de texto (y no sale en la que no lo está)', 'Corregida' in fila_lm3 and 'Corregida' not in fila_pr1, f'{fila_lm3} | {fila_pr1}')
    comprobar('Prácticas en pantalla: el progreso se ve como texto junto a la tarea', 'Necesito ayuda' in fila_lm3 and 'La estoy terminando' in fila_pr1)
    await abrir_subpestana_estudios(nav, 'semana')
    comprobar('Prácticas en pantalla: sin diferencias con el Excel no sale «Hoja de prácticas»', 'Hoja de prácticas' not in await texto_de(nav, 'main'))

    # Hecha aquí y sin terminar en el Excel
    await nav.evaluar(f'marcarTareaHecha("{pr1.get("id")}", "{dia}")')
    await nav.esperar(700)
    grupo = await texto_de(nav, '[aria-labelledby=titulo-pendientes-apuntar]')
    comprobar('Prácticas en pantalla: hecha aquí y sin terminar en el Excel → «Hoja de prácticas» dice qué marcar y dónde',
              'Hoja de prácticas' in grupo and 'Marca "La he terminado" en Práctica 01_01_01, Matemáticas' in grupo
              and 'Pendientes de apuntar o actualizar en el Excel' in grupo, grupo[:300])
    # Pendiente aquí y terminada en el Excel
    await nav.evaluar(f'deshacerTareaHecha({{ tareaId: "{lm1.get("id")}", copiaHechaId: null, fechaAnterior: null }})')
    await nav.esperar(700)
    grupo = await texto_de(nav, '[aria-labelledby=titulo-pendientes-apuntar]')
    comprobar('Prácticas en pantalla: pendiente aquí y terminada en el Excel → «Aquí está pendiente; en el Excel, terminada»',
              'Aquí está pendiente; en el Excel, terminada: Práctica 01_01_01, Lengua y Literatura' in grupo, grupo[:300])
    comprobar('Prácticas en pantalla: el contador suma las dos', '2' == (await texto_de(nav, '[aria-labelledby=titulo-pendientes-apuntar] .contador-texto')).strip())
    # En móvil la cabecera de la tarjeta no desborda (el título largo se parte en vez de empujar al botón de plegar)
    await nav.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL, height=ALTO_MOVIL, deviceScaleFactor=1, mobile=True)
    await nav.esperar(400)
    medidas = await nav.evaluar('''(() => { const c = document.querySelector("[aria-labelledby=titulo-pendientes-apuntar] > .tarjeta-cabecera");
        const t = c.closest(".tarjeta").getBoundingClientRect();
        return { ancho: c.scrollWidth, visible: c.clientWidth, derecha: Math.round(t.right - c.getBoundingClientRect().right) }; })()''')
    comprobar(f'Pendientes de apuntar a {ANCHO_MOVIL} px: la cabecera no desborda', medidas['ancho'] <= medidas['visible'], str(medidas))
    await nav.enviar('Emulation.clearDeviceMetricsOverride')
    await nav.esperar(300)
    # Cuando vuelven a coincidir, desaparecen
    await nav.evaluar(f'''deshacerTareaHecha({{ tareaId: "{pr1.get("id")}", copiaHechaId: null, fechaAnterior: null }})
        .then(() => marcarTareaHecha("{lm1.get("id")}", "{dia}"))''')
    await nav.esperar(700)
    comprobar('Prácticas en pantalla: cuando coinciden, la diferencia desaparece (y el bloque, si no queda nada)',
              not await nav.evaluar('!!document.querySelector("[aria-labelledby=titulo-pendientes-apuntar]")'))

    # El hueco de la Etapa 6 ya no está; el estado de la lectura sí, en Estudios y en Ajustes
    comprobar('Prácticas en pantalla: ya no está el hueco «Tus prácticas en el Excel»', 'Tus prácticas en el Excel' not in await texto_de(nav, 'main'))
    await abrir_subpestana_estudios(nav, 'fuentes')
    motivo = 'No encuentro tu nombre en la hoja de Matemáticas. Revisa «Tu nombre en el Excel» en Ajustes.'
    await nav.evaluar(f'guardarAjuste({{ nombreExcel: "Libro inventado", nombreAlumnoExcel: "Usuario Inventado", avisoPracticas: {json.dumps(motivo)} }})')
    await nav.esperar(700)
    comprobar('Prácticas en pantalla: el motivo del último fallo se ve en Estado de las fuentes', motivo in await texto_de(nav, '#estado-practicas-fuentes')
              and await nav.evaluar('!!document.querySelector("#estado-practicas-fuentes .icono")'))
    await nav.evaluar('location.hash = "#ajustes/fuentes"')
    await nav.esperar(700)
    comprobar('Prácticas en pantalla: y en Ajustes › Fuentes y copias, junto a «Tu nombre en el Excel»', motivo in await texto_de(nav, '#estado-practicas-ajustes'))
    await nav.evaluar(f'guardarAjuste({{ avisoPracticas: null, ultimaLecturaPracticas: new Date().toISOString() }})')
    await nav.esperar(700)
    comprobar('Prácticas en pantalla: si fue bien, dice cuándo se leyeron', re.search(r'Prácticas: leídas hoy a las \d\d:\d\d \(hace [^)]+\)\.', await texto_de(nav, '#estado-practicas-ajustes')) is not None)

    # Móvil a 390 px con el texto al 150 %: sin scroll horizontal
    await nav.evaluar(f'marcarTareaHecha("{pr1.get("id")}", "{dia}"); location.hash = "#estudios"')
    await nav.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
    await poner_tamano(nav, 150)
    await nav.esperar(900)
    await abrir_subpestana_estudios(nav, 'semana')
    ancho = await nav.evaluar('document.documentElement.scrollWidth')
    comprobar('Prácticas en pantalla: en móvil con el texto al 150 %, sin scroll horizontal', ancho <= ANCHO_MOVIL
              and await nav.evaluar('!!document.querySelector("#titulo-grupo-hoja-practicas")'), str(ancho))
    await nav.captura(os.path.join(carpeta, 'practicas-movil-150.png'))
    await poner_tamano(nav, 100)
    await nav.enviar('Emulation.clearDeviceMetricsOverride')

    await restaurar_colecciones(nav, copia)
    await nav.evaluar(f'guardarAjuste({{ ...{json.dumps(ajustes_antes)}, ultimaLecturaPracticas: null, avisoPracticas: null }}).then(() => simularHoy(null))')
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(500)


# ---------------------------------------------------------------------------
# Prácticas por apuntar en la Agenda: todas las que no figuran (hechas o no, pasadas o futuras)
# ---------------------------------------------------------------------------

async def bloque_por_apuntar(nav):
    return await texto_de(nav, '[aria-labelledby=titulo-pendientes-apuntar]')


async def probar_practicas_por_apuntar(nav, ultima_lectura_excel):
    dia = DIA_AGENDA_EJEMPLO
    await nav.evaluar(f'simularHoy("{dia}"); estadoEstudios.asignatura = null')
    copia = await guardar_colecciones(nav)
    await nav.evaluar('guardarAjuste({ ultimaLecturaPracticas: null, avisoPracticas: null })')
    LM, PR = 'Lengua y Literatura', 'Matemáticas'

    # 1) El caso real: una práctica hecha, con pendienteEnAgenda, no salía en ningún sitio
    await nav.evaluar(f'''store.set("tasks", "practica-hecha-por-apuntar", {{ id: "practica-hecha-por-apuntar", titulo: "Práctica 03_01_01",
        categoria: "estudios", origen: "excel", hojaOrigen: "practicas", asignatura: "lengua", codigoPractica: "03_01_01",
        claveFuente: "lengua::03_01_01", fecha: "{dia_mas(dia, 7)}", hecha: true, fechaHecha: "{dia_mas(dia, 1)}", aTiempo: true,
        pendienteEnAgenda: true, pendienteDeApuntar: false, tipo: "entrega", evaluable: true, creada: "{dia}",
        estadoEnExcel: {{ hecha: true, texto: "La he terminado", corregida: false }}, corregida: false }})''')
    await nav.evaluar('location.hash = "#estudios"')
    await nav.esperar(800)
    await abrir_subpestana_estudios(nav, 'semana')
    bloque = await bloque_por_apuntar(nav)
    comprobar('Por apuntar: una práctica hecha y pendiente de apuntar sale en Estudios, en «Hoja Agenda», con «Ya la apunté»',
              'Hoja Agenda' in bloque and 'Práctica 03_01_01' in bloque
              and await nav.evaluar('!!document.querySelector(\'[data-accion="ya-la-apunte"][data-tarea="practica-hecha-por-apuntar"]\')'), bloque[:300])
    await nav.evaluar('store.remove("tasks", "practica-hecha-por-apuntar")')

    # 2) Todas las prácticas leídas que no figuran en la Agenda, nuevas o no, hechas o no, pasadas o futuras
    await sincronizar_practicas_con_agenda(nav, [practica_leida(PR, '02_01_01', dia_mas(dia, -15), 'La he terminado')], dia, None)
    agenda = [{'asignatura': PR, 'titulo': 'Practicas Unidad 01_02_01', 'fecha': dia_mas(dia, 3)}]
    leidas = [
        practica_leida(PR, '02_01_01', dia_mas(dia, -15), 'La he terminado'),   # Ya conocida (sin marca): ahora se evalúa
        practica_leida(LM, '01_01_02', dia_mas(dia, 9)),                        # Futura, sin empezar
        practica_leida(LM, '01_01_01', dia_mas(dia, -20), 'La he terminado'),   # Pasada y hecha
        practica_leida(PR, '01_01_01', dia_mas(dia, -2), 'La estoy terminando'),# Pasada, sin terminar
        practica_leida(PR, '01_02_01', dia_mas(dia, 3)),                        # Figura en la Agenda
    ]
    resumen = await sincronizar_practicas_con_agenda(nav, leidas, dia, agenda) or {}
    p = await practicas_por_codigo(nav)
    por_apuntar = sorted(k for k, t in p.items() if t.get('pendienteEnAgenda'))
    comprobar('Por apuntar: toda práctica que no figura en la Agenda queda marcada (también las ya conocidas, las hechas y las pasadas)',
              por_apuntar == ['lengua 01_01_01', 'lengua 01_01_02', 'matematicas 01_01_01', 'matematicas 02_01_01']
              and resumen.get('paraApuntar') == 4, f'{por_apuntar} {json.dumps(resumen, ensure_ascii=False)}')
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(300)
    await nav.evaluar('location.hash = "#estudios"')
    await nav.esperar(800)
    await abrir_subpestana_estudios(nav, 'semana')
    orden = await nav.evaluar('''[...document.querySelectorAll('[aria-labelledby=titulo-grupo-hoja-agenda] .pendiente-apuntar')]
        .map(f => f.textContent.match(/Práctica \\d{2}_\\d{2}_\\d{2}/)?.[0] + " " + (f.textContent.includes("Lengua y Literatura") ? "LM" : "PR"))''')
    comprobar('Por apuntar: ordenadas por asignatura y fecha',
              orden == ['Práctica 01_01_01 LM', 'Práctica 01_01_02 LM', 'Práctica 02_01_01 PR', 'Práctica 01_01_01 PR'], str(orden))

    # «Copiar todas las filas»: una fila por línea, columnas separadas por tabuladores
    await nav.evaluar('window.copiadoEnPrueba = null; copiarAlPortapapeles = async (texto) => { window.copiadoEnPrueba = texto; return true; }; 0')
    await pulsar_si_hay(nav, '[data-accion="copiar-todas"]')
    copiado = (await nav.evaluar('window.copiadoEnPrueba') or '').split('\n')
    comprobar('Por apuntar: «Copiar todas las filas» da una fila por línea (asignatura, asunto y fecha con tabuladores), en el mismo orden',
              'Copiar todas las filas' in await texto_de(nav, '[data-accion="copiar-todas"]')
              and copiado == [f'{LM}\tPráctica 01_01_01\t{a_dma(dia_mas(dia, -20))}', f'{LM}\tPráctica 01_01_02\t{a_dma(dia_mas(dia, 9))}',
                              f'{PR}\tPráctica 02_01_01\t{a_dma(dia_mas(dia, -15))}', f'{PR}\tPráctica 01_01_01\t{a_dma(dia_mas(dia, -2))}'], str(copiado))

    # «Ya está en la Agenda con otro nombre» se respeta en las lecturas siguientes; sin Agenda no se cambia ninguna marca
    lm2 = p.get('lengua 01_01_02', {})
    await pulsar_si_hay(nav, f'[data-accion="en-agenda-con-otro-nombre"][data-tarea="{lm2.get("id")}"]')
    await sincronizar_practicas_con_agenda(nav, leidas, dia_mas(dia, 1), agenda)
    lm2 = (await practicas_por_codigo(nav)).get('lengua 01_01_02', {})
    comprobar('Por apuntar: «Ya está en la Agenda con otro nombre» no se vuelve a marcar', lm2.get('enAgendaConOtroNombre') and not lm2.get('pendienteEnAgenda'))
    agenda_con_todas = agenda + [{'asignatura': LM, 'titulo': 'Practicas 01_01_01', 'fecha': dia_mas(dia, -20)}]
    await sincronizar_practicas_con_agenda(nav, leidas, dia_mas(dia, 1), None)
    comprobar('Por apuntar: si la Agenda no se pudo leer, no cambia ninguna marca',
              (await practicas_por_codigo(nav)).get('lengua 01_01_01', {}).get('pendienteEnAgenda') is True)
    await sincronizar_practicas_con_agenda(nav, leidas, dia_mas(dia, 1), agenda_con_todas)
    comprobar('Por apuntar: cuando una lectura la encuentra en la Agenda (aunque sea pasada), deja de estar marcada',
              not (await practicas_por_codigo(nav)).get('lengua 01_01_01', {}).get('pendienteEnAgenda'))

    # «Marcar todas como ya apuntadas»: solo las prácticas
    propia = await nav.evaluar('crearTarea({ titulo: "Tarea de clase por apuntar", categoria: "estudios", asignatura: "musica", esDeClase: true })')
    await nav.esperar(500)
    await pulsar_si_hay(nav, '[data-accion="marcar-practicas-apuntadas"]')
    p = await practicas_por_codigo(nav)
    pendientes = [t for t in p.values() if t.get('pendienteEnAgenda')]
    propia_guardada = await nav.evaluar(f'store.get("tasks", "{propia.get("id")}")') or {}
    comprobar('Por apuntar: «Marcar todas como ya apuntadas» deja en espera todas las prácticas y no toca tus tareas de clase',
              len(pendientes) == 2 and all(t.get('apuntadaEl') for t in pendientes)
              and propia_guardada.get('pendienteDeApuntar') and not propia_guardada.get('apuntadaEl'),
              json.dumps([(t.get('codigoPractica'), t.get('apuntadaEl')) for t in pendientes]))
    bloque = await bloque_por_apuntar(nav)
    comprobar('Por apuntar: tras marcarlas, salen «Apuntada, en espera» y ya no se ofrece «Marcar todas»',
              bloque.count('Apuntada, en espera') == 2 and not await nav.evaluar('!!document.querySelector(\'[data-accion="marcar-practicas-apuntadas"]\')'), bloque[:300])
    await sincronizar_practicas_con_agenda(nav, leidas, dia_mas(dia, 2), agenda)
    comprobar('Por apuntar: las apuntadas siguen en espera mientras no estén en la Agenda',
              all(t.get('pendienteEnAgenda') and t.get('apuntadaEl') for t in (await practicas_por_codigo(nav)).values()
                  if t.get('codigoPractica') in ('01_01_01',) and t.get('asignatura') == 'matematicas'))
    await nav.evaluar(f'borrarTarea("{propia.get("id")}")')

    await restaurar_colecciones(nav, copia)
    await nav.evaluar('guardarAjuste({ ultimaLecturaPracticas: null, avisoPracticas: null }).then(() => simularHoy(null))')
    await nav.esperar(400)


async def probar_agenda_sin_duplicar_practicas(nav, ultima_lectura_excel):
    """Una fila de la Agenda que solo nombra prácticas conocidas no crea otra tarea, tampoco si la práctica llega en
    la misma sincronización (las prácticas se leen antes de sincronizar la Agenda)."""
    dia = DIA_AGENDA_EJEMPLO
    await nav.evaluar(f'simularHoy("{dia}")')
    copia = await guardar_colecciones(nav)
    ajustes_antes = await nav.evaluar('leerAjustes().then(a => ({ nombreExcel: a.nombreExcel ?? null, nombreAlumnoExcel: a.nombreAlumnoExcel ?? null, ultimaLecturaExcel: a.ultimaLecturaExcel ?? null }))')
    await nav.evaluar(f'guardarAjuste({{ nombreExcel: "Libro inventado", nombreAlumnoExcel: "Usuario Inventado", ultimaLecturaPracticas: null, avisoPracticas: null, ultimaLecturaExcel: {json.dumps(ultima_lectura_excel)} }})')
    LM, PR = 'Lengua y Literatura', 'Matemáticas'
    # Una práctica ya guardada de antes
    await sincronizar_practicas_con_agenda(nav, [practica_leida(PR, '05_01_01', dia_mas(dia, 4))], dia, None)
    filas = [
        {'asignatura': LM, 'titulo': 'Practicas Unidad 04_01_01, 04_01_02', 'fecha': dia_mas(dia, 6)},  # Las dos llegan en esta lectura
        {'asignatura': PR, 'titulo': 'Práctica 05_01_01', 'fecha': dia_mas(dia, 4)},                    # Ya guardada (copiada con «Copiar fila»)
        {'asignatura': LM, 'titulo': 'Practicas 04_01_01, 09_09_09', 'fecha': dia_mas(dia, 7)},          # Mezcla: una no se conoce
        {'asignatura': LM, 'titulo': 'Examen de la práctica 04_01_01', 'fecha': dia_mas(dia, 8)},         # Otro texto: tarea normal
        {'asignatura': PR, 'titulo': 'Practicas 04_01_01', 'fecha': dia_mas(dia, 9)},                     # Código de OTRA asignatura
    ]
    leidas = [practica_leida(LM, '04_01_01', dia_mas(dia, 6)), practica_leida(LM, '04_01_02', dia_mas(dia, 6)),
              practica_leida(PR, '05_01_01', dia_mas(dia, 4))]
    await nav.evaluar(f'''window.__fuentesAntes = fuentes;
        fuentes = {{ ...fuentes, leerExcel: async () => ({{ ok: true, filas: {json.dumps(filas)} }}),
                     leerPracticas: async () => ({{ ok: true, practicas: {json.dumps(leidas)}, avisos: [] }}) }}; 0''')
    await nav.evaluar('leerYSincronizar(FUENTE_EXCEL, {}).then(() => { fuentes = window.__fuentesAntes; })')
    await nav.esperar(400)
    de_agenda = await nav.evaluar('store.list("tasks").then(l => l.filter(t => t.origen === "excel" && !t.hojaOrigen && /\\d{2}_\\d{2}_\\d{2}/.test(t.titulo)).map(t => t.titulo).sort())')
    comprobar('Agenda y prácticas: una fila que solo nombra prácticas conocidas (de antes o de esta misma lectura) no crea tarea; si mezcla, lleva otro texto o es de otra asignatura, sí',
              de_agenda == ['Examen de la práctica 04_01_01', 'Practicas 04_01_01', 'Practicas 04_01_01, 09_09_09'], str(de_agenda))
    p = await practicas_por_codigo(nav)
    comprobar('Agenda y prácticas: esas prácticas figuran en la Agenda (no quedan por apuntar)',
              all(p.get(k, {}).get('id') and not p[k].get('pendienteEnAgenda') for k in ('lengua 04_01_01', 'lengua 04_01_02', 'matematicas 05_01_01')),
              json.dumps({k: t.get('pendienteEnAgenda') for k, t in p.items()}))

    await restaurar_colecciones(nav, copia)
    await nav.evaluar(f'guardarAjuste({{ ...{json.dumps(ajustes_antes)}, ultimaLecturaPracticas: null, avisoPracticas: null }}).then(() => simularHoy(null))')
    await nav.esperar(400)


# ---------------------------------------------------------------------------
# Asignatura que no está registrada: crearla y asignarla en un paso
# ---------------------------------------------------------------------------

async def probar_crear_asignatura_de_fuente(nav, ultima_lectura_excel):
    """El caso real: una fila del Excel con «filosofía» y sin esa asignatura registrada."""
    dia = DIA_AGENDA_EJEMPLO
    await nav.evaluar(f'simularHoy("{dia}"); estadoEstudios.asignatura = null')
    copia = await guardar_colecciones(nav)
    lectura_antes = await nav.evaluar('leerAjustes().then(a => a.ultimaLecturaExcel ?? null)')
    await nav.evaluar(f'quitarAsignatura("filosofia").then(() => guardarAjuste({{ ultimaLecturaExcel: {json.dumps(ultima_lectura_excel)} }}))')
    await leer_agenda(nav, f'filosofía\tActividad inventada de empleo\t{a_dma(dia_mas(dia, 5))}\nfilosofía\tOtra actividad inventada\t{a_dma(dia_mas(dia, 6))}')
    tarea = await nav.evaluar('store.list("tasks").then(l => l.find(t => t.titulo === "Actividad inventada de empleo"))') or {}
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(300)
    await nav.evaluar('location.hash = "#estudios"')
    await nav.esperar(800)
    await abrir_subpestana_estudios(nav, 'tareas')
    selector = f'[data-accion="crear-asignatura-de-fuente"][data-tarea="{tarea.get("id")}"]'
    boton = await texto_de(nav, selector)
    comprobar('Asignatura nueva: sin ninguna asignatura que encaje, se ofrece «Crear la asignatura «Filosofía» y asignarla»',
              not tarea.get('asignatura') and tarea.get('asignaturaEnFuente') == 'filosofía' and boton.strip() == 'Crear la asignatura «Filosofía» y asignarla', boton)
    await pulsar_si_hay(nav, selector)
    await nav.esperar(500)
    asignatura = await nav.evaluar('store.list("asignaturas").then(l => l.find(a => a.nombre === "Filosofía"))') or {}
    guardadas = await nav.evaluar('store.list("tasks").then(l => l.filter(t => t.asignaturaEnFuente === "filosofía").map(t => t.asignatura))') or []
    comprobar('Asignatura nueva: se crea con ese nombre ({ id, nombre, nombreCompleto, aliasExcel, aliasCanvas }) y el del Excel queda como alias',
              asignatura.get('nombreCompleto') == 'Filosofía' and asignatura.get('aliasExcel') == ['filosofía'] and asignatura.get('aliasCanvas') == [],
              json.dumps(asignatura, ensure_ascii=False))
    comprobar('Asignatura nueva: en un paso queda asignada esta tarea y las demás con ese nombre',
              asignatura.get('id') and all(a == asignatura['id'] for a in guardadas) and len(guardadas) == 2, str(guardadas))
    await leer_agenda(nav, f'filosofía\tActividad inventada de empleo\t{a_dma(dia_mas(dia, 5))}\nfilosofía\tTercera actividad inventada\t{a_dma(dia_mas(dia, 7))}')
    tercera = await nav.evaluar('store.list("tasks").then(l => l.filter(t => t.titulo === "Tercera actividad inventada" || t.titulo === "Actividad inventada de empleo").map(t => t.asignatura))') or []
    comprobar('Asignatura nueva: la siguiente lectura la reconoce (sin duplicar la tarea)',
              asignatura.get('id') and len(tercera) == 2 and all(a == asignatura['id'] for a in tercera), str(tercera))
    comprobar('Asignatura nueva: ya no se ofrece crearla', asignatura.get('id') and not await nav.evaluar(f'!!document.querySelector({json.dumps(selector)})'))
    await restaurar_colecciones(nav, copia)
    await nav.evaluar(f'guardarAjuste({{ ultimaLecturaExcel: {json.dumps(lectura_antes)} }}).then(() => simularHoy(null))')


# ---------------------------------------------------------------------------
# Práctica que vuelve a pendiente desde el Excel (y el camino contrario): en qué listas sale
# Prueba de regresión (4 nov): con el código de 576b691 ya pasaba; el caso real era una práctica de Matemáticas
# que se buscó en Lengua y Literatura.
# ---------------------------------------------------------------------------

async def etiqueta_dia_calendario(nav, dia):
    return await nav.evaluar(f'document.querySelector(\'.dia-calendario[data-dia="{dia}"]\')?.getAttribute("aria-label") || ""')


async def filas_estudios(nav, asignatura, filtro):
    """Pinta la lista de Estudios con esa asignatura y ese filtro; devuelve los títulos de sus filas."""
    lista = 'hechas-estudios' if filtro == 'hechas' else 'tareas-estudios'  # «Hechas» ya no es un filtro: tiene su tarjeta
    filtro = 'pendientes' if filtro == 'hechas' else filtro
    await nav.evaluar(f'estadoEstudios.asignatura = {json.dumps(asignatura)}; estadoEstudios.filtroTareas = {json.dumps(filtro)}; location.hash = "#hoy"')
    await nav.esperar(300)
    await nav.evaluar('location.hash = "#estudios"')
    await nav.esperar(700)
    await abrir_subpestana_estudios(nav, 'tareas')
    return await nav.evaluar(f'[...document.querySelectorAll("[data-lista={lista}] .fila-tarea-titulo")].map(e => e.textContent.trim())')


async def probar_practica_vuelve_a_pendiente(nav, ultima_lectura_excel):
    dia = DIA_AGENDA_EJEMPLO
    await nav.evaluar(f'simularHoy("{dia}")')
    copia = await guardar_colecciones(nav)
    await nav.evaluar('guardarAjuste({ ultimaLecturaPracticas: null, avisoPracticas: null })')
    LM, PR = 'Lengua y Literatura', 'Matemáticas'
    pasada = practica_leida(PR, '01_01_01', dia_mas(dia, -26), 'La he terminado', corregida=True)
    de_hoy = practica_leida(PR, '01_02_01', dia, 'La he terminado')
    otra = practica_leida(LM, '01_01_05', dia_mas(dia, 25), 'No he empezado')
    await sincronizar_practicas(nav, [pasada, de_hoy, otra], dia)
    p = await practicas_por_codigo(nav)
    id_pasada, id_hoy, id_otra = (p.get(k, {}).get('id') for k in ('matematicas 01_01_01', 'matematicas 01_02_01', 'lengua 01_01_05'))
    # Restos de «hecha» que no deben quedar al volver a pendiente
    await nav.evaluar(f'store.get("tasks", "{id_pasada}").then(t => store.set("tasks", t.id, {{ ...t, autoCompletada: true }}))')
    await nav.evaluar('location.hash = "#hoy/semana"; 0')
    await nav.esperar(700)
    hechas_antes = await nav.evaluar(JS_HECHAS_SEMANA)
    calendario_antes = await etiqueta_dia_calendario(nav, dia)
    await nav.evaluar('location.hash = "#hoy/proximas"; 0')
    await nav.esperar(600)
    comprobar('Vuelve a pendiente: antes, hechas (fuera de «Próximas tareas» y dentro de «Hechas»)',
              'Práctica 01_02_01' not in await texto_de(nav, '[aria-labelledby=titulo-proximos]')
              and {'Práctica 01_01_01', 'Práctica 01_02_01'} <= set(await filas_estudios(nav, 'matematicas', 'hechas')))

    # El Excel pasa a «No he empezado» y se sincroniza
    await sincronizar_practicas(nav, [{**pasada, 'texto': 'No he empezado', 'hecha': False}, {**de_hoy, 'texto': 'No he empezado', 'hecha': False}, otra], dia)
    guardadas = [await nav.evaluar(f'store.get("tasks", "{i}")') or {} for i in (id_pasada, id_hoy)]
    restos = [sorted(k for k in ('fechaHecha', 'aTiempo', 'autoCompletada') if k in t) for t in guardadas]
    comprobar('Vuelve a pendiente: hecha = false, sin fechaHecha, aTiempo ni autoCompletada, y progreso «No he empezado»',
              all(t.get('hecha') is False and t.get('progreso') == 'No he empezado' for t in guardadas) and restos == [[], []],
              json.dumps([restos, [t.get('progreso') for t in guardadas]], ensure_ascii=False))
    pendientes = await filas_estudios(nav, 'matematicas', 'pendientes')
    vencidas = await filas_estudios(nav, 'matematicas', 'vencidas')
    hechas = await filas_estudios(nav, 'matematicas', 'hechas')
    comprobar('Vuelve a pendiente: sale en los pendientes de SU asignatura (Matemáticas) en Estudios',
              {'Práctica 01_01_01', 'Práctica 01_02_01'} <= set(pendientes), str(pendientes))
    comprobar('Vuelve a pendiente: la de fecha pasada sale como vencida; ninguna sigue en «Hechas»',
              'Práctica 01_01_01' in vencidas and 'Práctica 01_01_01' not in hechas and 'Práctica 01_02_01' not in hechas, f'{vencidas} | {hechas}')
    await nav.evaluar('estadoEstudios.asignatura = null; estadoEstudios.filtroTareas = FILTRO_ESTUDIOS_INICIAL; location.hash = "#hoy/proximas"')
    await nav.esperar(700)
    calendario_despues = await etiqueta_dia_calendario(nav, dia)
    numero = lambda texto: int((re.search(r'(\d+) tareas?', texto) or [0, 0])[1])
    en_proximas = 'Práctica 01_02_01' in await texto_de(nav, '[aria-labelledby=titulo-proximos]')
    await nav.evaluar('location.hash = "#hoy/semana"; 0')
    await nav.esperar(600)
    comprobar('Vuelve a pendiente: la de hoy sale en «Próximas tareas» y en el calendario; la gráfica de hechas baja en una',
              en_proximas and numero(calendario_despues) == numero(calendario_antes) + 1
              and await nav.evaluar(JS_HECHAS_SEMANA) == hechas_antes - 1, f'{calendario_antes} → {calendario_despues} · {hechas_antes} → {await nav.evaluar(JS_HECHAS_SEMANA)}')

    # Camino contrario: pendiente → «La he terminado»
    hechas_antes = await nav.evaluar(JS_HECHAS_SEMANA)   # seguimos en «Semana»
    await sincronizar_practicas(nav, [{**pasada, 'texto': 'No he empezado', 'hecha': False}, {**de_hoy, 'texto': 'No he empezado', 'hecha': False},
                                      {**otra, 'texto': 'La he terminado', 'hecha': True}], dia)
    terminada = await nav.evaluar(f'store.get("tasks", "{id_otra}")') or {}
    comprobar('Camino contrario: «La he terminado» → hecha, con fecha de hecha la de la lectura y sin progreso',
              terminada.get('hecha') is True and terminada.get('fechaHecha') == dia and 'progreso' not in terminada, json.dumps(terminada, ensure_ascii=False)[:300])
    comprobar('Camino contrario: sale de los pendientes de su asignatura y entra en «Hechas»',
              'Práctica 01_01_05' not in await filas_estudios(nav, 'lengua', 'pendientes')
              and 'Práctica 01_01_05' in await filas_estudios(nav, 'lengua', 'hechas'))
    await nav.evaluar('estadoEstudios.asignatura = null; estadoEstudios.filtroTareas = FILTRO_ESTUDIOS_INICIAL; location.hash = "#hoy/semana"')
    await nav.esperar(700)
    comprobar('Camino contrario: la gráfica de hechas sube en una', await nav.evaluar(JS_HECHAS_SEMANA) == hechas_antes + 1)

    await restaurar_colecciones(nav, copia)
    await nav.evaluar('guardarAjuste({ ultimaLecturaPracticas: null, avisoPracticas: null }).then(() => simularHoy(null))')
    await nav.esperar(400)


async def guardar_nota_de_prueba(nav, tarea_id):
    """Pone una nota (7,5) a una tarea: guardarNotaDeTarea solo admite evaluables, así que antes la marca evaluable."""
    await nav.evaluar(f'store.get("tasks", {json.dumps(tarea_id)}).then(t => store.set("tasks", t.id, {{ ...t, evaluable: true }})).then(() => guardarNotaDeTarea({json.dumps(tarea_id)}, 75))')

# ---------------------------------------------------------------------------
# Hasta cuándo ha visto el panel el Excel (lastModifiedDateTime de sharepoint_search)
# ---------------------------------------------------------------------------

# Respuesta con la forma real de sharepoint_search: un objeto JSON por fichero y, al final, el total. Todos los
# valores son inventados (el contenido, el resumen y los enlaces reales llevan datos de otras personas).
TEXTO_BUSQUEDA_EJEMPLO = '\n'.join(json.dumps(objeto, ensure_ascii=False) for objeto in [
    {'uri': 'file:///unidad-a/ID-A', 'driveId': 'unidad-a', 'content': 'Texto inventado con {llaves}, [corchetes] y "comillas"',
     'isPartialContent': True, 'id': 'ID-A', 'name': 'Libro de clase.xlsx', 'summary': 'Resumen inventado', 'webUrl': 'https://ejemplo.org/a',
     'downloadUrl': None, 'size': None, 'lastModifiedDateTime': '2026-11-04T17:22:40.000Z', 'offset': 0},
    {'uri': 'file:///unidad-b/ID-B', 'driveId': 'unidad-b', 'content': 'Otro texto inventado', 'isPartialContent': True, 'id': 'ID-B',
     'name': 'Libro de clase (copia).xlsx', 'summary': 'Resumen inventado', 'webUrl': 'https://ejemplo.org/b', 'downloadUrl': None,
     'size': None, 'lastModifiedDateTime': '2026-10-20T10:05:00.000Z', 'offset': 1},
    {'totalResultCount': 2}])


async def anio_si_no_es_el_de_hoy(pagina, anio):
    """Devuelve « 2026» si el año de hoy en el panel (el de Madrid, o el de --fecha) no es «2026», y '' si lo es: así
    lo que se espera de formatearMomentoEnMadrid («4 nov 2026 a las…» desde 2027) no depende del día (M-07)."""
    return '' if (await evaluar_o_nada(pagina, 'obtenerHoyEnMadrid().slice(0, 4)')) == anio else f' {anio}'


async def probar_excel_guardado(nav):
    """Funciones puras: leer la respuesta de la búsqueda, elegir el fichero (por id antes que por nombre) y la frase
    con la hora de Madrid."""
    ficheros = await evaluar_o_nada(nav, f'interpretarBusquedaDeFicheros({json.dumps(TEXTO_BUSQUEDA_EJEMPLO)})')
    comprobar('Excel guardado: lee un objeto por fichero (el total del final no cuenta) y solo dirección, id, nombre y fecha',
              ficheros == [{'direccion': 'file:///unidad-a/ID-A', 'id': 'ID-A', 'nombre': 'Libro de clase.xlsx', 'guardadoEl': '2026-11-04T17:22:40.000Z'},
                           {'direccion': 'file:///unidad-b/ID-B', 'id': 'ID-B', 'nombre': 'Libro de clase (copia).xlsx', 'guardadoEl': '2026-10-20T10:05:00.000Z'}],
              json.dumps(ficheros, ensure_ascii=False))
    por_id = await evaluar_o_nada(nav, f'elegirFichero(interpretarBusquedaDeFicheros({json.dumps(TEXTO_BUSQUEDA_EJEMPLO)}), {{ id: "ID-B", nombre: "Libro de clase" }})')
    por_nombre = await evaluar_o_nada(nav, f'elegirFichero(interpretarBusquedaDeFicheros({json.dumps(TEXTO_BUSQUEDA_EJEMPLO)}), {{ nombre: "Libro de clase" }})')
    comprobar('Excel guardado: con varios ficheros elige por id antes que por nombre; sin id, el del nombre exacto',
              (por_id or {}).get('id') == 'ID-B' and (por_nombre or {}).get('id') == 'ID-A', f'{por_id} {por_nombre}')
    invierno = await evaluar_o_nada(nav, 'describirExcelGuardado("2026-11-04T17:22:40.000Z")')
    verano = await evaluar_o_nada(nav, 'describirExcelGuardado("2026-10-20T10:05:00.000Z")')
    anio = await anio_si_no_es_el_de_hoy(nav, '2026')
    comprobar('Excel guardado: la hora en UTC se dice en la hora de Madrid (también con el horario de verano)',
              invierno == f'Excel guardado en OneDrive el 4 nov{anio} a las 18:22 (hora de Madrid).'
              and verano == f'Excel guardado en OneDrive el 20 oct{anio} a las 12:05 (hora de Madrid).', f'{invierno} | {verano}')
    comprobar('Excel guardado: sin fecha, «No sé cuándo se guardó»',
              await evaluar_o_nada(nav, 'describirExcelGuardado(null)') == 'No sé cuándo se guardó el Excel en OneDrive.')


async def probar_excel_guardado_con_conector(nav, url=URL_PANEL, fecha_simulada=None):
    """Con el conector simulado: la fecha llega a la notificación de «Sincronizar ahora» y a Estado de las fuentes,
    la búsqueda se repite en cada sincronización y, con la dirección pegada, «No sé cuándo se guardó»."""
    base, conector = await leer_simulados_6b(nav)
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [base, conector]
        pestana, conexion, contexto = await abrir_pestana_aislada(navegador_cdp, url + '#estudios', guiones)
        try:
            await esperar_panel_listo(pestana, url)
            await pestana.evaluar('guardarAjuste({ nombreExcel: "Espacio de prueba 2026" })')
            await pestana.evaluar('leerYSincronizar(FUENTE_EXCEL, {})')
            aviso = await texto_de(pestana, '#notificacion')
            anio = await anio_si_no_es_el_de_hoy(pestana, '2026')
            comprobar('Excel guardado · «Sincronizar ahora» dice cuándo se guardó el Excel (hora de Madrid)',
                      f'Excel guardado en OneDrive el 2 nov{anio} a las 11:00 (hora de Madrid).' in aviso, aviso)
            await pestana.evaluar('location.hash = "#hoy"')
            await pestana.esperar(300)
            await pestana.evaluar('location.hash = "#estudios"')
            await pestana.esperar(800)
            await abrir_subpestana_estudios(pestana, 'fuentes')
            estado = await texto_de(pestana, '#excel-guardado-fuentes')
            comprobar('Excel guardado · Estado de las fuentes lo recuerda', estado == f'Excel guardado en OneDrive el 2 nov{anio} a las 11:00 (hora de Madrid).', estado)

            # Se guarda el Excel otra vez: la siguiente sincronización vuelve a buscar y trae la fecha nueva
            await pestana.evaluar('''window.__mcp.llamadas = []; window.__mcp.ficheros = [
                { uri: "file:///b!x/ID1", id: "ID1", name: "Espacio de prueba 2026.xlsx", content: "Texto inventado", lastModifiedDateTime: "2026-11-04T17:22:40.000Z" }]; 0''')
            await pestana.evaluar('leerYSincronizar(FUENTE_EXCEL, {})')
            busquedas = await pestana.evaluar('window.__mcp.llamadas.filter(l => l.herramienta === "sharepoint_search").length')
            aviso = await texto_de(pestana, '#notificacion')
            comprobar('Excel guardado · cada sincronización vuelve a buscar y trae la fecha nueva',
                      busquedas == 1 and f'el 4 nov{anio} a las 18:22 (hora de Madrid)' in aviso, f'{busquedas} · {aviso}')

            # Con la dirección pegada en vez del nombre no hay nada que buscar
            await pestana.evaluar('guardarAjuste({ nombreExcel: "file:///b!x/ID1" }).then(() => { window.__mcp.llamadas = []; })')
            await pestana.evaluar('leerYSincronizar(FUENTE_EXCEL, {})')
            aviso = await texto_de(pestana, '#notificacion')
            await pestana.esperar(600)
            comprobar('Excel guardado · con la dirección pegada: «No sé cuándo se guardó» (y Estado de las fuentes no enseña una fecha vieja)',
                      'No sé cuándo se guardó el Excel en OneDrive.' in aviso
                      and not await pestana.evaluar('!!document.querySelector("#excel-guardado-fuentes")'), aviso)
            await pestana.evaluar('0')
            comprobar('Excel guardado · sin errores de JavaScript', not pestana.errores_js, str(pestana.errores_js))
        finally:
            await conexion.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


async def probar_reglas_tipo(nav):
    casos = [('Test Tema 2.1 Final', 'excel', 'examen', True, 0), ('Examen de prácticas', 'excel', 'examen', True, 1),
             ('Trabajo Evaluable (Fracciones)', 'excel', 'entrega', True, 2), ('Final del test', 'excel', 'tarea', False, -1),
             ('EXÁMEN parcial', 'excel', 'examen', True, 1), ('Contestar el foro', 'excel', 'tarea', False, -1),
             ('Práctica 4 - Escalas 1', 'canvas', 'entrega', True, -1), ('Test Tema 2 Final', 'canvas', 'examen', True, 0)]
    for titulo, fuente, tipo_esperado, evaluable, regla in casos:
        resultado = await nav.evaluar(f'aplicarReglasTipo({json.dumps(titulo)}, "{fuente}", reglasTipoActuales(), canvasEsEvaluable())')
        comprobar(f'Reglas por defecto: «{titulo}» ({fuente}) → {tipo_esperado}', resultado == {'tipo': tipo_esperado, 'evaluable': evaluable, 'indiceRegla': regla}, str(resultado))

    await nav.evaluar('location.hash = "#ajustes/estudios"')
    await nav.esperar(600)
    comprobar('Reglas: las 3 por defecto y la casilla de Canvas marcada', await nav.evaluar('document.querySelectorAll("#form-reglas-tipo .regla").length') == 3
              and await nav.evaluar('document.querySelector("#form-reglas-tipo").elements.canvasEvaluable.checked'))

    async def probar(titulo, fuente='excel'):
        await nav.evaluar(f'(f => {{ f.elements.titulo.value = {json.dumps(titulo)}; f.elements.fuente.value = "{fuente}"; f.requestSubmit(); }})(document.querySelector("#form-probar-regla"))')
        await nav.esperar(200)
        return await nav.texto('#resultado-prueba-regla')
    texto = await probar('Test Tema 3 Final')
    comprobar('«Probar con un título»: tipo, evaluable y la regla', 'Examen · evaluable' in texto and 'regla 1 («test final»)' in texto, texto)
    texto = await probar('Entrega libre', 'canvas')
    comprobar('«Probar»: Canvas sin regla, evaluable por la casilla', 'Entrega · evaluable' in texto and 'ninguna regla encaja' in texto and 'todo lo de Canvas' in texto, texto)

    # Añadir una regla (se puede probar antes de guardar)
    await nav.pulsar('[data-accion="anadir-regla"]', 500)
    comprobar('«+ Añadir regla»: fila nueva con el foco en sus palabras', await nav.evaluar('document.querySelectorAll("#form-reglas-tipo .regla").length') == 4
              and await nav.evaluar('document.activeElement.id') == 'regla-palabras-3')
    await nav.evaluar('(f => { f.elements["palabras-3"].value = "práctica"; f.elements["tipo-3"].value = "entrega"; f.elements["evaluable-3"].checked = true; })(document.querySelector("#form-reglas-tipo"))')
    texto = await probar('Practica 9 de redes')
    comprobar('«Probar» usa también la regla aún sin guardar (y sin tildes)', 'Entrega · evaluable' in texto and 'regla 4' in texto, texto)
    await nav.pulsar('[data-accion="anadir-regla"]', 500)
    await nav.evaluar('document.querySelector("#form-reglas-tipo").requestSubmit()')
    await nav.esperar(400)
    comprobar('Guardar con una regla vacía: error en esa fila y no se guarda', await nav.se_ve('[data-error-regla="4"]') and await nav.evaluar('!ajustesEnMemoria.reglasTipo')
              and await nav.evaluar('document.activeElement.id') == 'regla-palabras-4')
    await nav.pulsar('[data-accion="quitar-regla"][data-indice="4"]', 500)
    await nav.pulsar('[data-accion="quitar-regla"][data-indice="1"]', 500)
    comprobar('«Quitar» conserva lo escrito sin guardar en las demás', await nav.evaluar('document.querySelector("#form-reglas-tipo").elements["palabras-2"].value') == 'práctica')
    await nav.evaluar('(f => { f.elements.canvasEvaluable.checked = false; f.requestSubmit(); })(document.querySelector("#form-reglas-tipo"))')
    await nav.esperar(500)
    reglas = await nav.evaluar('store.get("ajustes", "general").then(a => a.reglasTipo.map(r => r.palabras.join(" ") + ">" + r.tipo + (r.evaluable ? "+" : "-")))')
    comprobar('Reglas guardadas en orden', reglas == ['test final>examen+', 'trabajo evaluable>entrega+', 'práctica>entrega+'], str(reglas))
    elementos = await nav.evaluar('store.list("asignaturas").then(l => prepararElementosFuente("excel", [{ asignatura: "Matemáticas", titulo: "Práctica 9" }, { asignatura: "Matemáticas", titulo: "Examen parcial" }], l))')
    comprobar('Una lectura usa las reglas nuevas (práctica → entrega evaluable; «examen» ya no es regla)',
              (elementos[0]['tipo'], elementos[0]['evaluable'], elementos[1]['tipo'], elementos[1]['evaluable']) == ('entrega', True, 'tarea', False), str(elementos))
    comprobar('Sin «Todo lo de Canvas es evaluable»: lo de Canvas sin regla no es evaluable', await nav.evaluar('deducirTipoYEvaluable("Entrega libre", "canvas")') == {'tipo': 'entrega', 'evaluable': False})
    await nav.pulsar('[data-accion="reglas-por-defecto"]', 300)
    await nav.pulsar_opcion_dialogo(0, 700)
    # Por dentro quedan a null (los ajustes se guardan campo a campo, I-07); al leerlos, null = «no está»
    comprobar('«Restaurar reglas por defecto»', await nav.evaluar('leerAjustes().then(a => !("reglasTipo" in a) && !("canvasEvaluable" in a))')
              and await nav.evaluar('document.querySelectorAll("#form-reglas-tipo .regla").length') == 3 and await nav.evaluar('canvasEsEvaluable()'))


async def probar_notas_sin_doble_conversion(nav):
    copia_v2 = {'app': 'panel-tareas', 'version': 2, 'creada': '2026-10-20T10:00:00.000Z',
                'colecciones': {'tasks': [{'id': 'tn', 'titulo': 'Con nota', 'categoria': 'estudios', 'evaluable': True, 'hecha': True, 'origen': 'mia'}],
                                'notas': [{'id': 'nv', 'tareaId': 'tn', 'asignaturaId': None, 'nota': 7.5, 'fecha': '2026-10-20'}]}}
    async def importar(copia):
        await nav.evaluar('pedirFicheroJSON = async () => (' + json.dumps(copia) + ')')
        await nav.evaluar('importarCopia(); 0')
        await nav.esperar(400)
        if await nav.evaluar('document.querySelector("#dialogo").open'):
            await nav.pulsar_opcion_dialogo(0, 1200)
        await nav.esperar(600)
        return await nav.evaluar('store.get("notas", "nv")')
    primera = await importar(copia_v2)
    segunda = await importar(copia_v2)
    comprobar('Importar la misma copia v2 dos veces: 7,5 sigue siendo 75 (nunca 750)', primera['notaDecimas'] == 75 and segunda['notaDecimas'] == 75 and 'nota' not in segunda, f'{primera} {segunda}')
    copia_v3 = {**copia_v2, 'version': 3, 'colecciones': {**copia_v2['colecciones'], 'notas': [{'id': 'nv', 'tareaId': 'tn', 'asignaturaId': None, 'notaDecimas': 75, 'fecha': '2026-10-20'}]}}
    tercera = await importar(copia_v3)
    comprobar('Una copia v3 después de una v2: sigue en 75', tercera['notaDecimas'] == 75, str(tercera))
    await nav.evaluar('location.reload()')
    await nav.esperar(1500)
    comprobar('Al volver a abrir el panel (conversión de datos guardados): sigue en 75', await nav.evaluar('store.get("notas", "nv").then(n => n.notaDecimas)') == 75)
    comprobar('Convertir dos veces seguidas no cambia nada', await nav.evaluar('convertirColeccionesAVersionActual(convertirColeccionesAVersionActual({ notas: [{ id: "x", nota: 7.5 }] }, 2), 2).notas[0].notaDecimas') == 75)
# Mensajes de la consola que prueba_6b.js no cuenta como error (el segundo lo escribe el adaptador a propósito)
ERRORES_CONSOLA_PERMITIDOS_6B = ['ERR_TUNNEL', 'No se ha podido leer el Excel']


async def probar_canvas_google(nav, url=URL_PANEL, fecha_simulada=None):
    base = await leer_base_simulada(nav)
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [base]
        A, conexion_a, contexto_a = await abrir_pestana_canvas(navegador_cdp, url, guiones + [js_conector_google()])
        abiertas = [(conexion_a, contexto_a)]
        try:
            ev = lambda expresion: evaluar_o_nada(A, expresion)
            await esperar_hasta(A, 'fuentes.estado().then(e => e.canvas && e.canvas.disponible === true)', 8000)

            # Lectura normal
            r = await ev('fuentes.leerCanvas()') or {}
            elementos = r.get('elementos') or []
            comprobar('Canvas (Google): lee el calendario de Canvas y devuelve ok', r.get('ok') is True, json.dumps(r, ensure_ascii=False)[:300])
            comprobar('Canvas (Google): 4 elementos (se saltan el cancelado y el que no tiene título)', len(elementos) == 4, str(len(elementos)))
            por = {e.get('idFuente'): e for e in elementos}
            uno, dos = por.get('_aaa1', {}), por.get('_aaa2', {})
            comprobar('Canvas (Google): título y curso separados por los corchetes del final',
                      uno.get('titulo') == 'Práctica Uno' and uno.get('curso') == CURSO_CANVAS_A, json.dumps(uno, ensure_ascii=False))
            comprobar('Canvas (Google): de madrugada (04:59 UTC = 05:59 en Madrid) la entrega es a última hora del día anterior', uno.get('fecha') == '2026-11-09', str(uno.get('fecha')))
            comprobar('Canvas (Google): 22:55 UTC = 23:55 en Madrid: se queda en su día', dos.get('fecha') == '2026-11-10', str(dos.get('fecha')))
            f = lambda inicio: ev(f'fechaDeEventoGoogle({json.dumps(inicio)})')
            comprobar('Canvas (Google): en horario de verano 04:59 UTC = 06:59: también es del día anterior', await f({'dateTime': '2026-10-14T04:59:00Z'}) == '2026-10-13')
            comprobar('Canvas (Google): el límite: 06:59 UTC (07:59 en Madrid) es del día anterior y 07:00 UTC (08:00) es del mismo día',
                      await f({'dateTime': '2026-11-10T06:59:00Z'}) == '2026-11-09' and await f({'dateTime': '2026-11-10T07:00:00Z'}) == '2026-11-10')
            comprobar('Canvas (Google): un cambio de mes: 1 de diciembre de madrugada = 30 de noviembre', await f({'dateTime': '2026-12-01T04:59:00Z'}) == '2026-11-30')
            comprobar('Canvas (Google): un día completo no se toca y una hora mal escrita da null',
                      await f({'date': '2026-11-10'}) == '2026-11-10' and await ev('fechaDeEventoGoogle({ dateTime: "no es una fecha" })') is None
                      and await ev('typeof fechaDeEventoGoogle') == 'function')
            comprobar('Canvas (Google): un evento de día completo conserva su fecha', por.get('_aaa3', {}).get('fecha') == '2026-10-20')
            comprobar('Canvas (Google): sin corchetes: curso vacío y título entero',
                      por.get('_bbb1', {}).get('curso') == '' and por.get('_bbb1', {}).get('titulo') == 'Sin curso entre corchetes')
            comprobar('Canvas (Google): el idFuente es el id del evento', dos.get('idFuente') == '_aaa2')
            texto_r = json.dumps(r, ensure_ascii=False)
            comprobar('Canvas (Google): nunca se copia la descripción (nombres de otras personas)',
                      bool(elementos) and 'Alumno Falso' not in texto_r and 'Revisora' not in texto_r)
            llamadas = await ev('window.__google.llamadas') or []
            comprobar('Canvas (Google): solo se usan list_calendars y list_events, del servidor «Google Calendar»',
                      len(llamadas) == 3 and all(l['servidor'] == 'Google Calendar' and l['herramienta'] in ('list_calendars', 'list_events') for l in llamadas),
                      json.dumps([l['herramienta'] for l in llamadas]))
            eventos = [l for l in llamadas if l['herramienta'] == 'list_events']
            comprobar('Canvas (Google): lee el calendario de Canvas (no el principal) y pide la segunda página con su token',
                      len(eventos) == 2 and eventos[0]['entrada'].get('calendarId') == 'abc123@import.calendar.test'
                      and eventos[1]['entrada'].get('pageToken') == '1' and not eventos[0]['entrada'].get('pageToken'), json.dumps([l['entrada'] for l in eventos]))
            comprobar('Canvas (Google): el intervalo va en hora local sin zona (sin Z ni desfase)',
                      bool(eventos) and all(re.fullmatch(r'\d{4}-\d{2}-\d{2}T00:00:00', eventos[0]['entrada'].get(c, '')) for c in ('startTime', 'endTime')))
            consola = '|'.join(A.consola)
            comprobar('Canvas (Google): la consola no escribe títulos ni descripciones', 'Práctica Uno' not in consola and 'Alumno Falso' not in consola)

            # Elegir calendario
            cal = lambda lista, preferido: ev(f'elegirCalendarioDeCanvas({json.dumps(lista)}, {json.dumps(preferido)})')
            e = await cal([{'id': 'a', 'summary': 'Casa'}], '') or {}
            comprobar('Canvas (Google): ninguno con «Canvas»: no inventa uno y lo explica', e.get('id') is None and 'Canvas' in (e.get('motivo') or ''), str(e))
            dos_canvas = [{'id': 'a', 'summary': 'Canvas uno'}, {'id': 'b', 'summary': 'CANVAS dos'}]
            e = await cal(dos_canvas, '') or {}
            comprobar('Canvas (Google): dos con «Canvas»: pide elegir', e.get('id') is None and 'varios' in (e.get('motivo') or ''), str(e))
            e = await cal(dos_canvas, 'canvas DOS') or {}
            comprobar('Canvas (Google): el nombre puesto en Ajustes decide (sin importar mayúsculas)', e.get('id') == 'b', str(e))
            e = await cal([{'id': 'a', 'summary': 'Canvas uno'}], 'otro calendario') or {}
            comprobar('Canvas (Google): el nombre puesto no existe: lo dice', e.get('id') is None and 'Ajustes' in (e.get('motivo') or ''), str(e))
            await ev('window.__google.calendarios = [{ id: "z", summary: "Solo casa" }]')
            r = await ev('fuentes.leerCanvas()') or {}
            comprobar('Canvas (Google): sin calendario de Canvas: ok false con motivo',
                      r.get('ok') is False and 'Canvas' in (r.get('motivo') or '') and r.get('elementos') == [], str(r))
            await ev('window.__google.calendarios = [{ id: "abc123@import.calendar.test", summary: "Calendario (Canvas) X" }]')

            # Cosas que salen mal
            await ev('window.__google.fallo = "needs_reauth"')
            r = await ev('fuentes.leerCanvas()') or {}
            comprobar('Canvas (Google): sesión caducada: ok false y dice «Google Calendar»',
                      r.get('ok') is False and 'Google Calendar' in (r.get('motivo') or '') and 'Microsoft' not in (r.get('motivo') or ''), str(r))
            await ev('window.__google.fallo = "consent_required"')
            r = await ev('fuentes.leerCanvas()') or {}
            comprobar('Canvas (Google): sin permiso: lo explica', r.get('ok') is False and 'permitido' in (r.get('motivo') or ''), str(r))
            await ev('window.__google.fallo = null; window.__google.fallosPasajeros = 1; window.__google.llamadas = []')
            r = await ev('fuentes.leerCanvas()') or {}
            comprobar('Canvas (Google): un fallo pasajero se repite una vez y se lee', r.get('ok') is True, str(r)[:200])
            await ev('window.__google.paginas = Array.from({ length: 25 }, () => [{ id: "_x" + Math.random(), summary: "Otro [C]", start: { date: "2026-11-30" } }]); window.__google.fallo = null')
            r = await ev('fuentes.leerCanvas()') or {}
            comprobar('Canvas (Google): si no cabe entero, ok false (así no se dan por desaparecidas tareas)',
                      r.get('ok') is False and 'demasiados' in (r.get('motivo') or '') and r.get('elementos') == [], str(r)[:200])
            await ev('window.__google.paginas = [[]]')
            r = await ev('fuentes.leerCanvas()') or {}
            comprobar('Canvas (Google): un calendario vacío es una lectura correcta (ok true, 0 elementos)', r.get('ok') is True and r.get('elementos') == [])

            # El .ics a mano sigue funcionando, y da la misma fecha que Google (una sola regla de la madrugada)
            await ev('window.__google.llamadas = []')
            r = await ev('fuentes.leerCanvas({ texto: "BEGIN:VCALENDAR\\nBEGIN:VEVENT\\nUID:u1\\nSUMMARY:Algo [Curso]\\nDTSTART;VALUE=DATE:20261105\\nEND:VEVENT\\nEND:VCALENDAR" })') or {}
            comprobar('Canvas (Google): con texto se lee el texto, sin llamar al conector',
                      r.get('ok') and len(r.get('elementos') or []) == 1 and r['elementos'][0].get('titulo') == 'Algo'
                      and await ev('window.__google.llamadas.length') == 0, str(r))
            ics = lambda dtstart: ev(f'fuentes.leerCanvas({{ texto: "BEGIN:VCALENDAR\\nBEGIN:VEVENT\\nUID:u2\\nSUMMARY:Algo [Curso]\\nDTSTART:{dtstart}\\nEND:VEVENT\\nEND:VCALENDAR" }}).then(r => r.elementos[0].fecha)')
            casos_ics = {'20261110T045900Z': '2026-11-09', '20261014T045900Z': '2026-10-13', '20261110T065900Z': '2026-11-09',
                         '20261110T070000Z': '2026-11-10', '20261110T225500Z': '2026-11-10', '20261201T045900Z': '2026-11-30'}
            fechas_ics = {dt: await ics(dt) for dt in casos_ics}
            comprobar('Canvas (.ics a mano): la misma regla de la madrugada que Google (antes de las 8:00 locales = día anterior)',
                      fechas_ics == casos_ics, json.dumps(fechas_ics))

            # Sincronizar de verdad. Las fechas van después de hoy (el de la prueba, o el de --fecha): una entrega con fecha
            # anterior a hoy se crea ya hecha y una hecha no se toca, así que con fechas fijas la prueba dependía del día.
            # 04:59 UTC es de madrugada en Madrid (el día anterior) y 20:55 UTC es del mismo día en invierno y en verano.
            hoy = await ev('obtenerHoy()')
            dentro_de_5 = dia_mas(hoy, 5)
            await ev(f'''window.__google.paginas = [[
                {{ id: "_aaa1", summary: "Práctica Uno [1-GRUPO10AB26 - 02 Música]", start: {{ dateTime: "{dentro_de_5}T04:59:00Z" }}, status: "confirmed" }},
                {{ id: "_aaa2", summary: "Entregable Dos [1CSGR26 - Curso de Inventos (Lunes)]", start: {{ dateTime: "{dentro_de_5}T20:55:00Z" }}, status: "confirmed" }}]]''')
            await ev('store.set("asignaturas", "sis", { id: "sis", nombre: "Sistemas", nombreCompleto: "", aliasExcel: [], aliasCanvas: ["1-GRUPO10AB26 - 02 Música"] })')
            await ev('leerYSincronizar(FUENTE_CANVAS, {})')
            lista_canvas = '(store.list("tasks")).then(l => l.filter(t => t.origen === "canvas").map(t => ({ t: t.titulo, a: t.asignatura || null, f: t.fecha })))'
            tareas = await ev(lista_canvas) or []
            comprobar('Canvas (Google): crea las 2 tareas de Canvas con su fecha (la de madrugada, un día antes)',
                      sorted(t['f'] for t in tareas) == [dia_mas(hoy, 4), dentro_de_5], json.dumps(tareas, ensure_ascii=False))
            comprobar('Canvas (Google): reconoce la asignatura por el nombre del curso en Canvas', len([t for t in tareas if t['a']]) == 1, json.dumps(tareas, ensure_ascii=False))
            comprobar('Canvas (Google): apunta cuándo se leyó Canvas', bool(await ev('leerAjustes().then(a => a.ultimaSyncCanvas || null)')))
            await ev(f'window.__google.paginas = [[{{ id: "_aaa1", summary: "Práctica Uno [1-GRUPO10AB26 - 02 Música]", start: {{ dateTime: "{dia_mas(hoy, 7)}T04:59:00Z" }}, status: "confirmed" }}]]')
            await ev('leerYSincronizar(FUENTE_CANVAS, {})')
            tareas = await ev(lista_canvas) or []
            unos = [t for t in tareas if t['t'] == 'Práctica Uno']
            comprobar('Canvas (Google): un cambio de fecha en Google Calendar actualiza la tarea (sin duplicarla)',
                      len(unos) == 1 and unos[0]['f'] == dia_mas(hoy, 6), json.dumps(tareas, ensure_ascii=False))
            guardadas = await ev('store.list("tasks").then(l => JSON.stringify(l))') or ''
            comprobar('Canvas (Google): ninguna tarea guardada lleva la descripción del evento', 'Alumno Falso' not in guardadas and 'Repositorios asignados' not in guardadas and 'Práctica Uno' in guardadas)
            await ev('window.__google.fallo = "needs_reauth"')
            antes = await ev('store.list("tasks").then(l => JSON.stringify(l))')
            await ev('leerYSincronizar(FUENTE_CANVAS, {}).catch(() => null)')
            despues = await ev('store.list("tasks").then(l => JSON.stringify(l))')
            comprobar('Canvas (Google): si la lectura falla no se toca ninguna tarea', antes is not None and antes == despues)

            # Sin conector
            B, conexion_b, contexto_b = await abrir_pestana_canvas(navegador_cdp, url, guiones + [js_conector_google(), 'window.__sinMcp = true;'])
            abiertas.append((conexion_b, contexto_b))
            r = await evaluar_o_nada(B, 'fuentes.leerCanvas()') or {}
            comprobar('Canvas (Google): sin conector: ok false y lo explica', r.get('ok') is False and bool(r.get('motivo')), str(r))
            errores = errores_canvas(A) + errores_canvas(B)
            comprobar('Canvas (Google): sin errores en la consola', not errores, str(errores[:3]))
        finally:
            for conexion, contexto in abiertas:
                await conexion.close()
                await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


async def probar_canvas_no_lee_el_panel(nav, url=URL_PANEL, fecha_simulada=None):
    """Revisión de la versión 15: el lector de Canvas nunca lee el calendario «Panel de tareas» (aunque se elija en
    Ajustes) y nunca convierte en tarea un evento con la marca del panel, venga del calendario que venga. Todo inventado."""
    ev_nav = lambda expresion: evaluar_o_nada(nav, expresion)
    calendarios = json.dumps(CALENDARIOS_EJEMPLO)
    elegidos = await ev_nav(f'''[elegirCalendarioDeCanvas({calendarios}, "Panel de tareas"), elegirCalendarioDeCanvas({calendarios}, "panel@ejemplo.test"),
        elegirCalendarioDeCanvas({calendarios}, ""), elegirCalendarioDeCanvas([{{ id: "p", summary: "Panel de tareas" }}], "")]''') or []
    motivo = 'El calendario de Canvas elegido en Ajustes es «Panel de tareas», el que escribe el panel: no se lee.'
    comprobar('Canvas: elegir «Panel de tareas» como calendario de Canvas (por nombre o por id) no se lee y lo explica; sin nada puesto se elige el de Canvas',
              len(elegidos) == 4 and all(e.get('id') is None and motivo in (e.get('motivo') or '') for e in elegidos[:2])
              and elegidos[2] == {'id': 'abc123@import.calendar.test'} and elegidos[3].get('id') is None, str(elegidos))
    eventos = [
        {'id': 'e1', 'status': 'confirmed', 'summary': 'Entrega inventada [Curso Inventado]', 'start': {'date': '2030-01-10'}},
        {'id': 'e2', 'status': 'confirmed', 'summary': 'Asignatura Inventada: Tarea del panel', 'start': {'date': '2030-01-11'}, 'description': 'panel-tareas:tarea:abc'},
        {'id': 'e3', 'status': 'confirmed', 'summary': 'Paso inventado', 'start': {'date': '2030-01-12'}, 'description': 'Texto\npanel-tareas:paso:xyz'},
        {'id': 'e4', 'status': 'confirmed', 'summary': 'Otra entrega [Curso Inventado]', 'start': {'date': '2030-01-13'}, 'description': 'Enunciado sin marca'}]
    elementos = await ev_nav(f'elementosDeCanvasDeEventos({json.dumps(eventos, ensure_ascii=False)}).map(e => e.idFuente)')
    comprobar('Canvas: un evento con la marca del panel («panel-tareas:») se ignora aunque venga de otro calendario; los demás se leen',
              elementos == ['e1', 'e4'], str(elementos))
    ics = '\r\n'.join(['BEGIN:VCALENDAR', 'BEGIN:VEVENT', 'UID:u1', 'SUMMARY:Entrega inventada [Curso Inventado]', 'DTSTART;VALUE=DATE:20300110', 'END:VEVENT',
                       'BEGIN:VEVENT', 'UID:u2', 'SUMMARY:Tarea del panel', 'DTSTART;VALUE=DATE:20300111', 'DESCRIPTION:panel-tareas:tarea:abc', 'END:VEVENT', 'END:VCALENDAR'])
    leidos = await ev_nav(f'leerCalendarioICS({json.dumps(ics)}).map(e => e.idFuente)')
    comprobar('Canvas (.ics a mano): un evento con la marca del panel tampoco se lee', leidos == ['u1'], str(leidos))

    base = await leer_base_simulada(nav)
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [base, js_conector_google()]
        A, conexion, contexto = await abrir_pestana_canvas(navegador_cdp, url, guiones)
        try:
            ev = lambda expresion: evaluar_o_nada(A, expresion)
            await ev('guardarAjuste({ calendarioCanvas: "Panel de tareas" }).then(() => { location.hash = "#estudios"; })')
            await A.esperar(600)
            await abrir_subpestana_estudios(A, 'fuentes')
            tareas_antes = await ev('store.list("tasks").then(l => l.length)')
            await ev('window.__google.llamadas = []; document.querySelector("#notificacion-texto").textContent = ""; leerCanvasDesdeBoton(); 0')
            await esperar_hasta(A, 'document.querySelector("#notificacion-texto").textContent !== ""', 8000)
            await A.esperar(500)
            llamadas = await ev('window.__google.llamadas.map(l => l.herramienta + ":" + (l.entrada && l.entrada.calendarId || ""))') or []
            aviso = await ev('document.querySelector("#estado-canvas-fuentes")?.textContent || ""') or ''
            comprobar('Canvas: con «Panel de tareas» elegido en Ajustes no lee ningún evento, no crea tareas y Estado de las fuentes lo explica en naranja',
                      not any(l.startswith('list_events') for l in llamadas) and await ev('store.list("tasks").then(l => l.length)') == tareas_antes
                      and motivo in aviso, f'{llamadas} | {aviso}')
            await ev('guardarAjuste({ calendarioCanvas: null, avisoCanvas: null })')
        finally:
            await conexion.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)



async def probar_limpiar_fantasmas_canvas(nav, url=URL_PANEL, fecha_simulada=None):
    """Revisión de la versión 15, parte 2: las tareas de Canvas cuyo idFuente es un evento con la marca del panel
    («fantasmas») se detectan al actualizar el calendario, no se limpian solas, y «Limpiar N tareas de prueba de Canvas»
    las descarta en un lote con «Deshacer». Dos dispositivos. Todo inventado."""
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [JS_BASE_DOS_DISPOSITIVOS, js_conector_google()]
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, guiones)
        conexion_b = None
        try:
            ev = lambda expresion, pestana=A: evaluar_o_nada(pestana, expresion)
            hoy = await ev('obtenerHoy()')
            dia = dia_mas(hoy, 3)
            tarea = lambda id_, origen, id_fuente, titulo: {'id': id_, 'titulo': titulo, 'categoria': 'estudios', 'origen': origen, 'tipo': 'tarea', 'evaluable': False,
                                                            'hecha': False, 'pendienteDeApuntar': False, 'fecha': dia, 'creada': hoy, 'claveFuente': f'|{titulo.lower()}',
                                                            **({'idFuente': id_fuente} if id_fuente else {})}
            tareas = [tarea('t-excel-1', 'excel', None, 'Entrega inventada uno'), tarea('t-excel-2', 'excel', None, 'Entrega inventada dos'),
                      tarea('t-fantasma-1', 'canvas', 'ev-panel-1', 'Asignatura Inventada: Entrega inventada uno'),
                      tarea('t-fantasma-2', 'canvas', 'ev-panel-2', 'Asignatura Inventada: Entrega inventada dos'),
                      tarea('t-canvas-real', 'canvas', 'ev-canvas-real', 'Entrega de Canvas inventada')]
            panel = [{'id': f'ev-panel-{n}', 'summary': f'Entrega inventada {"uno" if n == 1 else "dos"}', 'description': f'panel-tareas:tarea:t-excel-{n}',
                      'start': {'date': dia}, 'end': {'date': dia_mas(dia, 1)}, 'status': 'confirmed', 'created': '2026-11-01T10:00:00Z'} for n in (1, 2)]
            await ev(f'''window.__latenciaMs = 1; window.__retrasoEventosMs = 5; window.__google.panel = {json.dumps(panel, ensure_ascii=False)};
                Promise.all({json.dumps(tareas, ensure_ascii=False)}.map(t => store.set("tasks", t.id, t))).then(() => {{ location.hash = "#estudios"; }})''')
            await A.esperar(800)
            await abrir_subpestana_estudios(A, 'fuentes')
            boton = lambda pestana=A: ev('document.querySelector(\'[data-accion="limpiar-fantasmas-canvas"]\')?.textContent.trim() || ""', pestana)
            comprobar('Fantasmas: sin actualizar el calendario no se sabe cuáles son, y no sale el botón', await boton() == '')

            r = await ev('actualizarCalendarioDelPanel().then(r => ({ ok: r.ok }))') or {}
            await A.esperar(600)
            estados = await ev('store.list("tasks").then(l => l.filter(t => t.origen === "canvas").map(t => t.id + ":" + !!t.descartada).sort())')
            comprobar('Fantasmas: al actualizar el calendario se apuntan las tareas de Canvas cuyo idFuente es un evento con la marca, sin limpiar nada solo',
                      r.get('ok') is True and await ev('leerAjustes().then(a => (a.canvasFantasmas || []).slice().sort())') == ['t-fantasma-1', 't-fantasma-2']
                      and estados == ['t-canvas-real:false', 't-fantasma-1:false', 't-fantasma-2:false'], f'{r} {estados}')
            comprobar('Fantasmas: en Estado de las fuentes › Canvas sale «Limpiar 2 tareas de prueba de Canvas»', await boton() == 'Limpiar 2 tareas de prueba de Canvas', await boton())

            # El otro dispositivo también lo ve
            pestana_b, conexion_b = await abrir_otra_pestana(navegador_cdp, contexto, url + '#estudios', guiones)
            await esperar_panel_listo(pestana_b, url)
            await ev('window.__latenciaMs = 1; window.__retrasoEventosMs = 5; location.hash = "#estudios"; 0', pestana_b)
            await abrir_subpestana_estudios(pestana_b, 'fuentes')
            await esperar_hasta(pestana_b, '!!document.querySelector(\'[data-accion="limpiar-fantasmas-canvas"]\')', 5000)
            comprobar('Fantasmas: el otro dispositivo ve el mismo botón', await boton(pestana_b) == 'Limpiar 2 tareas de prueba de Canvas', await boton(pestana_b))

            # A limpia: un lote, descartadas (no borradas), la real ni se toca, «Deshacer»
            # Se cuentan solo los lotes de fuera: uno dentro de otro (descartar una tarea abre el suyo) sigue siendo el mismo lote
            await ev('window.__lotes = 0; window.__nivelLote = 0; const real = store.enLote; store.enLote = async (t) => { if (window.__nivelLote++ === 0) window.__lotes++; '
                     'try { return await real.call(store, t); } finally { window.__nivelLote--; } }; '
                     'document.querySelector("#notificacion-texto").textContent = ""; document.querySelector(\'[data-accion="limpiar-fantasmas-canvas"]\').click(); 0')
            await A.esperar(800)
            estados = await ev('store.list("tasks").then(l => l.filter(t => t.origen === "canvas").map(t => t.id + ":" + !!t.descartada).sort())')
            aviso = await ev('document.querySelector("#notificacion-texto").textContent') or ''
            marcas = await ev('Promise.all(["t-fantasma-1", "t-fantasma-2", "t-canvas-real"].map(id => store.get("tasks", id).then(t => !!t.fantasmaDelPanel)))')
            comprobar('Fantasmas: al limpiarlas quedan marcadas fantasmaDelPanel (para no contar nunca al unir); la real no',
                      marcas == [True, True, False], str(marcas))
            comprobar('Fantasmas: «Limpiar» las descarta en un solo lote (no las borra) y no toca la tarea de Canvas real ni las del Excel',
                      estados == ['t-canvas-real:false', 't-fantasma-1:true', 't-fantasma-2:true'] and await ev('window.__lotes') == 1
                      and await ev('store.list("tasks").then(l => l.filter(t => t.origen === "excel" && !t.descartada).length)') == 2, f'{estados} {await ev("window.__lotes")}')
            comprobar('Fantasmas: el aviso lo dice y ofrece «Deshacer»; el botón desaparece',
                      '2 tareas de prueba de Canvas descartadas' in aviso and await ev('document.querySelector("#notificacion-accion")?.textContent') == 'Deshacer'
                      and await boton() == '', aviso)
            await esperar_hasta(pestana_b, '!document.querySelector(\'[data-accion="limpiar-fantasmas-canvas"]\')', 5000)
            comprobar('Fantasmas: en el otro dispositivo el botón también desaparece', await boton(pestana_b) == '')
            await ev('document.querySelector("#notificacion-accion").click(); 0')
            await A.esperar(800)
            estados = await ev('store.list("tasks").then(l => l.filter(t => t.origen === "canvas").map(t => t.id + ":" + !!t.descartada).sort())')
            await esperar_hasta(pestana_b, '!!document.querySelector(\'[data-accion="limpiar-fantasmas-canvas"]\')', 5000)
            comprobar('Fantasmas: «Deshacer» las devuelve las dos y el botón vuelve a salir (también en el otro dispositivo)',
                      estados == ['t-canvas-real:false', 't-fantasma-1:false', 't-fantasma-2:false'] and await boton() == 'Limpiar 2 tareas de prueba de Canvas'
                      and await boton(pestana_b) == 'Limpiar 2 tareas de prueba de Canvas', str(estados))
            # Ahora limpia B
            await ev('document.querySelector(\'[data-accion="limpiar-fantasmas-canvas"]\').click(); 0', pestana_b)
            await esperar_hasta(A, '!document.querySelector(\'[data-accion="limpiar-fantasmas-canvas"]\')', 5000)
            estados = await ev('store.list("tasks").then(l => l.filter(t => t.origen === "canvas").map(t => t.id + ":" + !!t.descartada).sort())')
            comprobar('Fantasmas: si limpia el otro dispositivo, aquí desaparece el botón y las dos quedan descartadas',
                      estados == ['t-canvas-real:false', 't-fantasma-1:true', 't-fantasma-2:true'] and await boton() == '', str(estados))
            errores = [e for e in errores_canvas(A) if 'calendario Panel de tareas' not in str(e)]
            comprobar('Fantasmas: sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await conexion_a.close()
            if conexion_b:
                await conexion_b.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)



async def probar_union_canvas(nav, url=URL_PANEL, fecha_simulada=None):
    """Revisión de la versión 15, parte 3: una tarea del Excel y su entrega de Canvas se ven como una. Siempre las tres
    condiciones (asignatura + fecha + título equivalente); la fecha de madrugada sin corregir solo vale para unir;
    ambiguas no se unen; hecha y descartar afectan a las dos; «Separar» se mantiene (también desde otro dispositivo);
    la unión caduca si la del Excel ya no está. Títulos, asignaturas e ids inventados."""
    ev_nav = lambda expresion: evaluar_o_nada(nav, expresion)
    # Títulos equivalentes
    pares = [('Práctica 5- Pygame inventado', 'Práctica 5 - Pygame inventado', True), ('Práctica 3 Github inventado', 'Práctica 3 - Github inventado', True),
             ('Trabajo evaluable (Mapa inventado)', 'Test Tema 2.1 Final', False), ('Test', 'Test Tema 1.3 Final', False),
             ('Práctica 3 Ramas inventadas y GitHub', 'Práctica 3 - Ramas inventadas', True), ('Práctica 3 Arrays inventados', 'Práctica 4 Arrays inventados', False),
             ('Práctica 6 Juego', 'Práctica 6 Calculadora', False), ('Examen inventado', 'Examen inventado', True)]
    obtenidos = [await ev_nav(f'titulosEquivalentes({json.dumps(a)}, {json.dumps(b)})') for a, b, _ in pares]
    comprobar('Unir: títulos equivalentes (iguales sin puntuación, uno dentro del otro con 8 letras o más, misma práctica con una palabra en común) y no equivalentes',
              obtenidos == [esperado for _, _, esperado in pares], str(obtenidos))
    asignatura = {'id': 'asig-inventada', 'nombre': 'Asignatura Inventada', 'nombreCompleto': 'Asignatura Inventada Completa'}
    quitados = await ev_nav(f'[quitarPrefijoDeAsignatura("Asignatura Inventada: Práctica 2", {json.dumps(asignatura)}), quitarPrefijoDeAsignatura("Tema 3: Arrays", {json.dumps(asignatura)})]')
    comprobar('Unir: el prefijo «Asignatura: » de Canvas se quita solo si es el nombre de su asignatura', quitados == ['Práctica 2', 'Tema 3: Arrays'], str(quitados))
    await nav.enviar('Emulation.setTimezoneOverride', timezoneId='Europe/Madrid')
    fechas = await ev_nav('[fechasDeEventoGoogle({ dateTime: "2030-03-12T04:59:00Z" }), fechasDeEventoGoogle({ dateTime: "2030-03-12T12:00:00Z" }), fechasDeEventoGoogle({ date: "2030-03-12" }), '
                          'elementosDeCanvasDeEventos([{ id: "e", status: "confirmed", summary: "Entrega [Curso]", start: { dateTime: "2030-03-12T04:59:00Z" } }])[0], '
                          'leerCalendarioICS("BEGIN:VEVENT\\r\\nUID:u\\r\\nSUMMARY:Entrega [Curso]\\r\\nDTSTART:20300312T045900Z\\r\\nEND:VEVENT")[0]]') or []
    await nav.enviar('Emulation.setTimezoneOverride', timezoneId='')
    comprobar('Unir: un evento de madrugada (5:59 en Madrid) da su fecha corregida (día anterior) y además la sin corregir, por Google y por el .ics; los demás, solo la fecha',
              fechas[:3] == [{'fecha': '2030-03-11', 'fechaSinCorregir': '2030-03-12'}, {'fecha': '2030-03-12'}, {'fecha': '2030-03-12'}]
              and fechas[3].get('fecha') == '2030-03-11' and fechas[3].get('fechaSinCorregir') == '2030-03-12'
              and fechas[4].get('fecha') == '2030-03-11' and fechas[4].get('fechaSinCorregir') == '2030-03-12', json.dumps(fechas, ensure_ascii=False))

    # La regla con tareas inventadas
    D = '2030-03-12'
    t = lambda id_, origen, titulo, fecha=D, **extra: {'id': id_, 'titulo': titulo, 'categoria': 'estudios', 'origen': origen, 'asignatura': 'asig-inventada',
                                                        'fecha': fecha, 'hecha': False, 'tipo': 'tarea', 'evaluable': False, 'pendienteDeApuntar': False, **extra}
    casos = {
        'misma asignatura y día, distintas': ([t('x1', 'excel', 'Trabajo evaluable inventado'), t('x2', 'excel', 'Test inventado final'),
                                              t('c1', 'canvas', 'Cuestionario de repaso inventado')], {}),
        'pareja equivalente': ([t('x1', 'excel', 'Práctica 3 - Github inventado'), t('x2', 'excel', 'Test inventado final'),
                               t('c1', 'canvas', 'Práctica 3 Github inventado')], {'c1': 'x1'}),
        'ambigua': ([t('x1', 'excel', 'Práctica 7 - Robots inventados'), t('x2', 'excel', 'Práctica 7 - Robots inventados entrega final'),
                    t('c1', 'canvas', 'Práctica 7 Robots inventados')], {}),
        'madrugada (sin corregir = Excel)': ([t('x1', 'excel', 'Práctica 5 - Pygame inventado'), t('c1', 'canvas', 'Práctica 5- Pygame inventado', '2030-03-11', fechaSinCorregir=D)], {'c1': 'x1'}),
        'un día de diferencia sin madrugada': ([t('x1', 'excel', 'Práctica 5 - Pygame inventado'), t('c1', 'canvas', 'Práctica 5- Pygame inventado', '2030-03-11')], {}),
        'otra asignatura': ([t('x1', 'excel', 'Práctica 3 - Github inventado'), {**t('c1', 'canvas', 'Práctica 3 Github inventado'), 'asignatura': 'otra'}], {}),
        'separadas': ([t('x1', 'excel', 'Práctica 3 - Github inventado'), t('c1', 'canvas', 'Práctica 3 Github inventado', noUnirCon=['x1'])], {}),
        'la del Excel ya no está': ([t('x1', 'excel', 'Práctica 3 - Github inventado', yaNoEstaEnFuente=True), t('c1', 'canvas', 'Práctica 3 Github inventado')], {}),
        'con prefijo de asignatura': ([t('x1', 'excel', 'Trabajo evaluable inventado'), t('c1', 'canvas', 'Asignatura Inventada: Trabajo evaluable inventado')], {'c1': 'x1'}),
        'con una fantasma ya limpiada': ([t('x1', 'excel', 'Trabajo evaluable inventado'), t('c1', 'canvas', 'Trabajo evaluable inventado'),
                                         t('g1', 'canvas', 'Asignatura Inventada: Trabajo evaluable inventado', descartada=True, fantasmaDelPanel=True)], {'c1': 'x1'}),
    }
    resultados_union = {}
    for nombre, (tareas, _) in casos.items():
        r = await ev_nav(f'(r => ({{ uniones: Object.fromEntries(r.uniones), ambiguas: r.ambiguas }}))(calcularUnionesCanvas({json.dumps(tareas, ensure_ascii=False)}, [{json.dumps(asignatura)}]))')
        resultados_union[nombre] = r
    comprobar('Unir: dos tareas distintas de la misma asignatura y día NO se unen; una pareja equivalente SÍ; una ambigua no (y se cuenta)',
              (resultados_union['misma asignatura y día, distintas'] or {}).get('uniones') == {}
              and (resultados_union['pareja equivalente'] or {}).get('uniones') == {'c1': 'x1'}
              and (resultados_union['ambigua'] or {}).get('uniones') == {} and (resultados_union['ambigua'] or {}).get('ambiguas') == 1,
              json.dumps(resultados_union, ensure_ascii=False)[:600])
    comprobar('Unir: la fecha sin corregir de madrugada vale para unir; un día de diferencia sin madrugada, no (no es un margen general)',
              (resultados_union['madrugada (sin corregir = Excel)'] or {}).get('uniones') == {'c1': 'x1'}
              and (resultados_union['un día de diferencia sin madrugada'] or {}).get('uniones') == {}, json.dumps(resultados_union, ensure_ascii=False)[:600])
    comprobar('Unir: otra asignatura, separadas con «Separar» o la del Excel que ya no está: no se unen; con el prefijo de su asignatura, sí',
              all((resultados_union[n] or {}).get('uniones') == {} for n in ('otra asignatura', 'separadas', 'la del Excel ya no está'))
              and (resultados_union['con prefijo de asignatura'] or {}).get('uniones') == {'c1': 'x1'}, json.dumps(resultados_union, ensure_ascii=False)[:600])
    comprobar('Unir: una tarea fantasma ya limpiada (fantasmaDelPanel) no cuenta: la entrega real se une sin quedar ambigua',
              (resultados_union['con una fantasma ya limpiada'] or {}).get('uniones') == {'c1': 'x1'}
              and (resultados_union['con una fantasma ya limpiada'] or {}).get('ambiguas') == 0, json.dumps(resultados_union.get('con una fantasma ya limpiada'), ensure_ascii=False))

    # Con datos guardados, en dos dispositivos
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [JS_BASE_DOS_DISPOSITIVOS, js_conector_google()]
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, guiones)
        conexion_b = None
        try:
            ev = lambda expresion, pestana=A: evaluar_o_nada(pestana, expresion)
            hoy = await ev('obtenerHoy()')
            F = dia_mas(hoy, 4)
            tareas = [t('x1', 'excel', 'Práctica 3 - Github inventado', F), t('x2', 'excel', 'Test inventado final', F),
                      t('c1', 'canvas', 'Práctica 3 Github inventado', F, idFuente='ev-c1'), t('c2', 'canvas', 'Cuestionario inventado', F, idFuente='ev-c2')]
            await ev(f'''window.__latenciaMs = 1; window.__retrasoEventosMs = 5;
                (async () => {{ await store.set("asignaturas", "asig-inventada", {json.dumps(asignatura)});
                  for (const t of {json.dumps(tareas, ensure_ascii=False)}) await store.set("tasks", t.id, t);
                  await guardarUnionesCanvas(); location.hash = "#estudios"; }})()''')
            await A.esperar(900)
            await abrir_subpestana_estudios(A, 'tareas')
            unidas = await ev('store.list("tasks").then(l => l.filter(t => t.origen === "canvas").map(t => t.id + ":" + (t.unidaA || "-")).sort())')
            lista = await ev('document.querySelector("[data-lista=tareas-estudios]")?.innerText || ""') or ''
            comprobar('Unir: se guarda en la de Canvas (unidaA) y en Estudios se ve UNA: la del Excel con «También en Canvas»; la otra de Canvas sigue sola',
                      unidas == ['c1:x1', 'c2:-'] and lista.count('Práctica 3') == 1 and 'También en Canvas' in lista and 'Cuestionario inventado' in lista
                      and 'Test inventado final' in lista, f'{unidas} | {lista[:400]}')
            # Marcar hecha la unida: las dos, en un lote; «Deshacer» devuelve las dos
            await ev('window.__lotes = 0; const real = store.enLote; store.enLote = (t) => { window.__lotes++; return real.call(store, t); }; 0')
            registro = await ev('marcarTareaHecha("x1")')
            hechas = await ev('Promise.all(["x1", "c1"].map(id => store.get("tasks", id).then(t => !!t.hecha)))')
            await ev(f'deshacerTareaHecha({json.dumps(registro)})')
            deshechas = await ev('Promise.all(["x1", "c1"].map(id => store.get("tasks", id).then(t => !!t.hecha)))')
            comprobar('Unir: marcar hecha la unida marca las dos en un solo lote, y «Deshacer» desmarca las dos',
                      hechas == [True, True] and deshechas == [False, False] and await ev('window.__lotes') >= 2, f'{hechas} {deshechas} {registro}')
            # Descartar la unida: las dos; «Deshacer» (recuperar) devuelve las dos
            await ev('descartarTarea("x1")')
            descartadas = await ev('Promise.all(["x1", "c1", "c2"].map(id => store.get("tasks", id).then(t => !!t.descartada)))')
            await ev('recuperarTarea("x1")')
            recuperadas = await ev('Promise.all(["x1", "c1"].map(id => store.get("tasks", id).then(t => !!t.descartada)))')
            comprobar('Unir: descartar la unida descarta las dos (la otra de Canvas no), y «Deshacer» devuelve las dos',
                      descartadas == [True, True, False] and recuperadas == [False, False], f'{descartadas} {recuperadas}')
            # «Separar»: se ven las dos; otra lectura y otro dispositivo no las vuelven a unir
            await ev('location.hash = "#estudios"; 0')
            await A.esperar(500)
            boton = await ev('(b => b ? { texto: b.textContent.trim(), alto: b.getBoundingClientRect().height } : null)(document.querySelector(\'[data-accion="separar-de-canvas"][data-tarea="x1"]\'))')
            await ev('document.querySelector(\'[data-accion="separar-de-canvas"][data-tarea="x1"]\')?.click(); 0')
            await A.esperar(700)
            c1 = await ev('store.get("tasks", "c1")') or {}
            await ev('guardarUnionesCanvas()')
            sigue = await ev('store.get("tasks", "c1")') or {}
            pestana_b, conexion_b = await abrir_otra_pestana(navegador_cdp, contexto, url + '#estudios', guiones)
            await esperar_panel_listo(pestana_b, url)
            await abrir_subpestana_estudios(pestana_b, 'tareas')
            await ev('window.__latenciaMs = 1; window.__retrasoEventosMs = 5; 0', pestana_b)
            await ev('guardarUnionesCanvas()', pestana_b)
            await A.esperar(600)
            en_b = await ev('store.get("tasks", "c1")', pestana_b) or {}
            lista = await ev('document.querySelector("[data-lista=tareas-estudios]")?.innerText || ""') or ''
            comprobar('Unir: «Separar de Canvas» (44 px) las separa: se ven las dos, y ni otra lectura ni otro dispositivo las vuelven a unir',
                      bool(boton) and boton.get('alto', 0) >= 44 and not c1.get('unidaA') and c1.get('noUnirCon') == ['x1']
                      and not sigue.get('unidaA') and not en_b.get('unidaA') and en_b.get('noUnirCon') == ['x1'] and lista.count('Práctica 3') == 2, f'{boton} {c1} {en_b}')
            await ev('document.querySelector("#notificacion-accion")?.click(); 0')
            await A.esperar(600)
            comprobar('Unir: «Deshacer» de «Separar» las vuelve a unir', (await ev('store.get("tasks", "c1")') or {}).get('unidaA') == 'x1')
            # La unión caduca: la del Excel ya no está en el Excel
            await ev('store.get("tasks", "x1").then(t => store.set("tasks", "x1", { ...t, yaNoEstaEnFuente: true })).then(() => guardarUnionesCanvas())')
            await A.esperar(600)
            lista = await ev('document.querySelector("[data-lista=tareas-estudios]")?.innerText || ""') or ''
            comprobar('Unir: si la del Excel ya no está (o ya no casa), la unión caduca y la de Canvas vuelve a verse sola',
                      not (await ev('store.get("tasks", "c1")') or {}).get('unidaA') and lista.count('Práctica 3') == 2, lista[:300])
            # Ambiguas: línea naranja con el contador en Estado de las fuentes
            await ev(f'''(async () => {{ await store.set("tasks", "x1", {json.dumps(t('x1', 'excel', 'Práctica 7 - Robots inventados', F), ensure_ascii=False)});
                await store.set("tasks", "x3", {json.dumps(t('x3', 'excel', 'Práctica 7 - Robots inventados entrega final', F), ensure_ascii=False)});
                await store.set("tasks", "c1", {json.dumps(t('c1', 'canvas', 'Práctica 7 Robots inventados', F), ensure_ascii=False)});
                await guardarUnionesCanvas(); }})()''')
            await A.esperar(600)
            await abrir_subpestana_estudios(A, 'fuentes')
            ambigua = await ev('''(e => e ? { texto: e.textContent.trim(), icono: !!e.querySelector("svg") } : null)(document.querySelector("#uniones-ambiguas"))''') or {}
            comprobar('Unir: un caso ambiguo no se une y Estado de las fuentes lo cuenta en una línea naranja con icono',
                      not (await ev('store.get("tasks", "c1")') or {}).get('unidaA')
                      and ambigua.get('texto') == '1 entrega de Canvas podría ser la misma que más de una tarea del Excel (o al revés): no se ha unido.' and ambigua.get('icono'), str(ambigua))
            errores = [e for e in errores_canvas(A)]
            comprobar('Unir: sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await conexion_a.close()
            if conexion_b:
                await conexion_b.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)



CURSO_MOVIDO = '1-XXINV99 - 06 Curso Inventado de Entornos'


async def probar_mover_alias(nav, url=URL_PANEL, fecha_simulada=None):
    """Revisión de la versión 16, parte 1: un nombre de Canvas guardado en la asignatura equivocada (A) se arregla con
    «Moverlo de A a B»: lo quita de A, lo pone en B, pasa a B sus tareas (también hechas), deja en su sitio la que
    pusiste a mano, recalcula la unión con el Excel y la siguiente lectura no duplica nada. «Deshacer» lo devuelve
    todo. Dos dispositivos. Todo inventado."""
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [JS_BASE_DOS_DISPOSITIVOS, js_conector_google()]
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, guiones)
        conexion_b = None
        try:
            ev = lambda expresion, pestana=A: evaluar_o_nada(pestana, expresion)
            hoy = await ev('obtenerHoy()')
            F = dia_mas(hoy, 4)
            pasado = dia_mas(hoy, -10)
            ia = {'id': 'asig-ia-inv', 'nombre': 'Inventos IA', 'nombreCompleto': 'Inventos de Inteligencia', 'aliasExcel': [], 'aliasCanvas': [CURSO_MOVIDO]}
            entornos = {'id': 'asig-ent-inv', 'nombre': 'Entornos Inventados', 'nombreCompleto': 'Curso Inventado de Entornos', 'aliasExcel': [], 'aliasCanvas': []}
            base = lambda id_, origen, titulo, fecha, asignatura, **extra: {'id': id_, 'titulo': titulo, 'categoria': 'estudios', 'origen': origen, 'asignatura': asignatura,
                                                                           'fecha': fecha, 'hecha': False, 'tipo': 'tarea', 'evaluable': False, 'pendienteDeApuntar': False, 'creada': hoy, **extra}
            de_canvas = lambda id_, titulo, fecha, asignatura, **extra: base(id_, 'canvas', titulo, fecha, asignatura, asignaturaEnFuente=CURSO_MOVIDO, idFuente=f'ev-{id_}', **extra)
            tareas = [base('x1', 'excel', 'Práctica 3 - Github inventado', F, 'asig-ent-inv', asignaturaEnFuente='Entornos Inventados'),
                      de_canvas('c1', 'Práctica 3 Github inventado', F, 'asig-ia-inv'),
                      de_canvas('c2', 'Cuestionario inventado ya hecho', pasado, 'asig-ia-inv', hecha=True, fechaHecha=pasado),
                      # La que se reasignó a mano a Entornos: editarla no cambia su clave (sigue siendo la de A)
                      de_canvas('c3', 'Entregable inventado reasignado', F, 'asig-ent-inv')]
            await ev(f'''window.__latenciaMs = 1; window.__retrasoEventosMs = 5;
                (async () => {{ await store.set("asignaturas", "asig-ia-inv", {json.dumps(ia, ensure_ascii=False)});
                  await store.set("asignaturas", "asig-ent-inv", {json.dumps(entornos, ensure_ascii=False)});
                  for (const t of {json.dumps(tareas, ensure_ascii=False)}) await store.set("tasks", t.id, {{ ...t, claveFuente: t.origen === "canvas"
                    ? calcularClaveFuente("asig-ia-inv", t.titulo) : calcularClaveFuente(t.asignatura, t.titulo) }});
                  await guardarUnionesCanvas(); location.hash = "#estudios"; }})()''')
            await A.esperar(900)
            await abrir_subpestana_estudios(A, 'asignaturas')
            comprobar('Mover nombre: de partida, la pareja Excel + Canvas no se une (la de Canvas está en la asignatura equivocada)',
                      not (await ev('store.get("tasks", "c1")') or {}).get('unidaA'))

            # En B (Estudios › Editar alias): el aviso «ya es un nombre de A» ofrece «Moverlo de A a B»
            await ev(f'''estadoEstudios.editandoAlias = "asig-ent-inv"; programarRepintado(); 0''')
            await A.esperar(500)
            await ev(f'''(f => {{ f.elements.aliasCanvas.value = {json.dumps(CURSO_MOVIDO)}; f.requestSubmit(); }})(document.querySelector('[data-formulario="alias"][data-asignatura="asig-ent-inv"]')); 0''')
            await A.esperar(600)
            aviso_b = await ev('''(f => f ? { error: f.querySelector(".error-campo").textContent, boton: f.querySelector('[data-accion="mover-alias"]')?.textContent.trim() || "",
                alto: f.querySelector('[data-accion="mover-alias"]')?.getBoundingClientRect().height || 0 } : null)(document.querySelector('[data-formulario="alias"][data-asignatura="asig-ent-inv"]'))''') or {}
            comprobar('Mover nombre: en B, el aviso «ya es un nombre de A» dice qué hacer y ofrece «Moverlo de A a B» (44 px)',
                      'ya es un nombre de Inventos IA' in aviso_b.get('error', '') and 'muévelo aquí' in aviso_b.get('error', '')
                      and aviso_b.get('boton') == 'Moverlo de Inventos IA a Entornos Inventados' and aviso_b.get('alto', 0) >= 44, str(aviso_b))

            # En A (Ajustes › Asignaturas): quitarlo sin destino sigue bloqueado, pero el aviso dice qué tareas y ofrece mover
            await ev('estadoEstudios.editandoAlias = null; estadoAsignaturasAjustes.editando = "asig-ia-inv"; location.hash = "#ajustes/estudios"; 0')
            await A.esperar(700)
            await ev('''(f => { f.elements.aliasCanvas.value = ""; f.requestSubmit(); })(document.querySelector('[data-formulario="asignatura"][data-asignatura="asig-ia-inv"]')); 0''')
            await A.esperar(600)
            aviso_a = await ev('''(f => f ? { error: f.querySelector(".error-campo").textContent, boton: f.querySelector('[data-accion="mover-alias"]')?.textContent.trim() || "",
                destino: f.querySelector("[data-mover-destino]")?.value || "" } : null)(document.querySelector('[data-formulario="asignatura"][data-asignatura="asig-ia-inv"]'))''') or {}
            sigue = await ev('store.get("asignaturas", "asig-ia-inv").then(a => a.aliasCanvas)')
            fecha_corta = await ev(f'formatearFechaCorta({json.dumps(F)})')
            comprobar('Mover nombre: en A, quitarlo sin destino sigue bloqueado; el aviso dice qué tareas lo usan (título y fecha, también la reasignada a mano) y «pasará a B»',
                      sigue == [CURSO_MOVIDO] and '3 tareas usan este nombre' in aviso_a.get('error', '')
                      and f'«Práctica 3 Github inventado» ({fecha_corta})' in aviso_a.get('error', '') and 'Pasará a Entornos Inventados' in aviso_a.get('error', ''), str(aviso_a))
            comprobar('Mover nombre: en A, el aviso ofrece «Moverlo de A a B» con B ya elegida (la asignatura que le pusiste a mano a una de sus tareas)',
                      aviso_a.get('boton') == 'Moverlo de Inventos IA a Entornos Inventados' and aviso_a.get('destino') == 'asig-ent-inv', str(aviso_a))

            # Pulsar: confirmación en la página (no confirm()) con cuántas cambian, también las hechas
            await ev('window.__lotes = 0; window.__nivelLote = 0; const real = store.enLote; store.enLote = async (t) => { if (window.__nivelLote++ === 0) window.__lotes++; '
                     'try { return await real.call(store, t); } finally { window.__nivelLote--; } }; '
                     'window.confirm = () => { window.__usoConfirm = true; return true; }; '
                     '''document.querySelector('[data-formulario="asignatura"][data-asignatura="asig-ia-inv"] [data-accion="mover-alias"]').click(); 0''')
            await A.esperar(500)
            dialogo = await ev('(d => ({ abierto: d.open, texto: d.innerText }))(document.querySelector("#dialogo"))') or {}
            comprobar('Mover nombre: antes de mover, la página pide confirmar y dice cuántas tareas cambian de asignatura (también las hechas) y cuáles se quedan',
                      dialogo.get('abierto') and '2 tareas cambian de asignatura' in dialogo.get('texto', '') and 'Cuestionario inventado ya hecho' in dialogo.get('texto', '')
                      and 'Se quedan en la asignatura que les pusiste a mano' in dialogo.get('texto', '') and not await ev('!!window.__usoConfirm'), dialogo.get('texto', '')[:500])
            await ev('document.querySelector(\'#dialogo-botones [data-indice="0"]\').click(); 0')
            await A.esperar(900)

            estado = lambda pestana=A: ev('''Promise.all([store.list("asignaturas"), store.list("tasks")]).then(([as, ts]) => ({
                ia: as.find(a => a.id === "asig-ia-inv").aliasCanvas, ent: as.find(a => a.id === "asig-ent-inv").aliasCanvas,
                tareas: Object.fromEntries(ts.filter(t => t.origen === "canvas").map(t => [t.id, { asignatura: t.asignatura, clave: t.claveFuente, unidaA: t.unidaA || null }])) }))''', pestana)
            movido = await estado() or {}
            clave_b = lambda titulo: ev(f'calcularClaveFuente("asig-ent-inv", {json.dumps(titulo)})')
            claves_b = {id_: await clave_b(t['titulo']) for id_, t in (('c1', tareas[1]), ('c2', tareas[2]), ('c3', tareas[3]))}
            tareas_m = movido.get('tareas', {})
            comprobar('Mover nombre: quita el nombre de A, lo pone en B y pasa a B sus tareas (también la hecha), en un solo lote',
                      movido.get('ia') == [] and movido.get('ent') == [CURSO_MOVIDO]
                      and all(tareas_m.get(i, {}).get('asignatura') == 'asig-ent-inv' for i in ('c1', 'c2', 'c3')) and await ev('window.__lotes') == 1,
                      f'{movido} lotes={await ev("window.__lotes")}')
            comprobar('Mover nombre: todas las que vinieron con ese nombre (también la reasignada a mano) quedan con la clave que calculará la siguiente lectura',
                      all(tareas_m.get(i, {}).get('clave') == claves_b[i] for i in claves_b), str(tareas_m))
            comprobar('Mover nombre: recalcula la unión: la pareja Excel + Canvas que separaba la asignatura equivocada ya es una',
                      tareas_m.get('c1', {}).get('unidaA') == 'x1', str(tareas_m.get('c1')))
            aviso = await ev('document.querySelector("#notificacion-texto").textContent') or ''
            comprobar('Mover nombre: el aviso lo dice y ofrece «Deshacer»',
                      'movido de Inventos IA a Entornos Inventados' in aviso and await ev('document.querySelector("#notificacion-accion")?.textContent') == 'Deshacer', aviso)

            # El otro dispositivo lo ve
            pestana_b, conexion_b = await abrir_otra_pestana(navegador_cdp, contexto, url + '#estudios', guiones)
            await esperar_panel_listo(pestana_b, url)
            await ev('window.__latenciaMs = 1; window.__retrasoEventosMs = 5; location.hash = "#estudios"; 0', pestana_b)
            await pestana_b.esperar(800)
            await abrir_subpestana_estudios(pestana_b, 'tareas')
            en_b = await estado(pestana_b) or {}
            lista_b = await ev('document.querySelector("[data-lista=tareas-estudios]")?.innerText || ""', pestana_b) or ''
            comprobar('Mover nombre: el otro dispositivo ve el nombre en B y una sola «Práctica 3», con «También en Canvas»',
                      en_b.get('ent') == [CURSO_MOVIDO] and en_b.get('ia') == [] and lista_b.count('Práctica 3') == 1 and 'También en Canvas' in lista_b, f'{en_b} | {lista_b[:300]}')

            # «Deshacer» lo devuelve todo (también en el otro dispositivo)
            await ev('document.querySelector("#notificacion-accion").click(); 0')
            await A.esperar(900)
            deshecho = await estado() or {}
            clave_a = {i: await ev(f'calcularClaveFuente("asig-ia-inv", {json.dumps(t["titulo"])})') for i, t in (('c1', tareas[1]), ('c2', tareas[2]), ('c3', tareas[3]))}
            tareas_d = deshecho.get('tareas', {})
            await esperar_hasta(pestana_b, 'store.get("asignaturas", "asig-ia-inv").then(a => (a.aliasCanvas || []).length === 1)', 5000)
            en_b = await estado(pestana_b) or {}
            comprobar('Mover nombre: «Deshacer» lo devuelve todo: el nombre a A, cada tarea a su asignatura y su clave, y la unión deshecha (también en el otro dispositivo)',
                      deshecho.get('ia') == [CURSO_MOVIDO] and deshecho.get('ent') == []
                      and [tareas_d.get(i, {}).get('asignatura') for i in ('c1', 'c2', 'c3')] == ['asig-ia-inv', 'asig-ia-inv', 'asig-ent-inv']
                      and all(tareas_d.get(i, {}).get('clave') == clave_a[i] for i in clave_a) and not tareas_d.get('c1', {}).get('unidaA')
                      and en_b.get('ia') == [CURSO_MOVIDO] and en_b.get('ent') == [], f'{deshecho} | B: {en_b}')

            # Ahora lo mueve el otro dispositivo, desde B (Ajustes), y después llega una lectura de Canvas
            await ev('estadoAsignaturasAjustes.editando = "asig-ent-inv"; location.hash = "#ajustes/estudios"; 0', pestana_b)
            await pestana_b.esperar(700)
            await ev(f'''(f => {{ f.elements.aliasCanvas.value = {json.dumps(CURSO_MOVIDO)}; f.requestSubmit(); }})(document.querySelector('[data-formulario="asignatura"][data-asignatura="asig-ent-inv"]')); 0''', pestana_b)
            await pestana_b.esperar(600)
            await ev('''document.querySelector('[data-formulario="asignatura"][data-asignatura="asig-ent-inv"] [data-accion="mover-alias"]').click(); 0''', pestana_b)
            await pestana_b.esperar(500)
            await ev('document.querySelector(\'#dialogo-botones [data-indice="0"]\').click(); 0', pestana_b)
            await esperar_hasta(A, 'store.get("asignaturas", "asig-ent-inv").then(a => (a.aliasCanvas || []).length === 1)', 5000)
            comprobar('Mover nombre: también se puede mover desde el otro dispositivo (desde B, en Ajustes), y aquí se ve',
                      ((await estado()) or {}).get('ent') == [CURSO_MOVIDO] and ((await estado()) or {}).get('ia') == [])
            leidos = [{'curso': CURSO_MOVIDO, 'titulo': t['titulo'], 'fecha': t['fecha'], 'idFuente': t['idFuente']} for t in tareas[1:]]
            resumen = await ev(f'sincronizarFuente("canvas", {json.dumps(leidos, ensure_ascii=False)})') or {}
            despues = await ev('store.list("tasks").then(l => l.filter(t => t.origen === "canvas").map(t => t.titulo + (t.yaNoEstaEnFuente ? " (ya no está)" : "")).sort())')
            comprobar('Mover nombre: movido desde el otro dispositivo, la siguiente lectura de Canvas no crea duplicados ni marca ninguna «ya no está»',
                      despues == sorted(t['titulo'] for t in tareas[1:]) and resumen.get('importadas') == 0 and resumen.get('sinAsignatura') == 0,
                      f'{despues} {resumen}')
            comprobar('Mover nombre: y la pareja sigue unida después de la lectura', (await ev('store.get("tasks", "c1")') or {}).get('unidaA') == 'x1')
            errores = errores_canvas(A) + errores_canvas(pestana_b)
            comprobar('Mover nombre: sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await conexion_a.close()
            if conexion_b:
                await conexion_b.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


async def probar_canvas_sin_asignatura(nav, url=URL_PANEL, fecha_simulada=None):
    """Revisión de la versión 16, parte 3: «N sin asignatura conocida» de Canvas dice cuáles son. Estado de las fuentes ›
    Canvas lista las tareas de la última lectura que siguen sin asignatura (título, fecha, estado y curso) y deja
    asignarlas desde ahí; las de prueba ya limpiadas se nombran como tales y no se asignan. Todo inventado."""
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        A, conexion, contexto = await abrir_pestana_canvas(navegador_cdp, url, ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else [])
                                                           + [JS_BASE_DOS_DISPOSITIVOS, js_conector_google()])
        try:
            ev = lambda expresion: evaluar_o_nada(A, expresion)
            hoy = await ev('obtenerHoy()')
            F, pasado = dia_mas(hoy, 6), dia_mas(hoy, -6)
            curso_x, curso_y = 'XX99 - Curso Inventado Sin Alias', 'YY99 - Otro Curso Inventado'
            eventos = [evento_google('_s1', f'Entrega inventada pendiente [{curso_x}]', {'date': F}),
                       evento_google('_s2', f'Entrega inventada pasada [{curso_x}]', {'date': pasado}),
                       evento_google('_s3', f'Entrega inventada descartada [{curso_y}]', {'date': F}),
                       evento_google('_s4', f'Entrega inventada conocida [{CURSO_CANVAS_A}]', {'date': F})]
            asignaturas = [{'id': 'asig-sis-inv', 'nombre': 'Sistemas Inventados', 'aliasExcel': [], 'aliasCanvas': [CURSO_CANVAS_A]},
                           {'id': 'asig-nueva-inv', 'nombre': 'Asignatura Inventada Tres', 'aliasExcel': [], 'aliasCanvas': []}]
            descartada = {'id': 't-desc', 'titulo': 'Entrega inventada descartada', 'categoria': 'estudios', 'origen': 'canvas', 'tipo': 'entrega', 'evaluable': False,
                          'hecha': False, 'pendienteDeApuntar': False, 'fecha': F, 'creada': hoy, 'asignaturaEnFuente': curso_y, 'idFuente': '_s3',
                          'descartada': True, 'descartadaEl': hoy}
            await ev(f'''window.__latenciaMs = 1; window.__retrasoEventosMs = 5; window.__google.paginas = [{json.dumps(eventos, ensure_ascii=False)}];
                (async () => {{ for (const a of {json.dumps(asignaturas, ensure_ascii=False)}) await store.set("asignaturas", a.id, a);
                  const d = {json.dumps(descartada, ensure_ascii=False)}; await store.set("tasks", d.id, {{ ...d, claveFuente: calcularClaveFuente(d.asignaturaEnFuente, d.titulo) }});
                  await guardarAjuste({{ ultimaSyncCanvas: "2026-01-01T00:00:00Z" }});
                  location.hash = "#estudios"; }})()''')
            await A.esperar(700)
            await abrir_subpestana_estudios(A, 'fuentes')
            await ev('document.querySelector("#notificacion-texto").textContent = ""; document.querySelector(\'[data-accion="leer-canvas"]\').click(); 0')
            await esperar_hasta(A, '!!document.querySelector("#canvas-sin-asignatura") && document.querySelector("#notificacion-texto").textContent !== ""', 8000)
            aviso = await ev('document.querySelector("#notificacion-texto").textContent') or ''
            bloque = await ev('document.querySelector("#canvas-sin-asignatura")?.innerText || ""') or ''
            corta = lambda dia: ev(f'formatearFechaCorta({json.dumps(dia)})')
            comprobar('Sin asignatura: el aviso cuenta 3 sin asignatura conocida y Estado de las fuentes › Canvas dice cuáles (título, fecha, estado y curso)',
                      '3 sin asignatura conocida' in aviso and '3 tareas de la última lectura siguen sin asignatura' in bloque
                      and 'Entrega inventada pendiente' in bloque and f'{await corta(F)} · pendiente · en Canvas: «{curso_x}»' in bloque
                      # La pasada ya no se marca hecha sola (Etapa 4: entrega por confirmar)
                      and f'{await corta(pasado)} · pendiente' in bloque
                      and 'Entrega inventada descartada' in bloque and 'descartada · en Canvas' in bloque
                      and 'Entrega inventada conocida' not in bloque, f'{aviso} | {bloque}')
            botones = await ev('[...document.querySelectorAll(\'[data-accion="asignar-de-canvas"]\')].map(b => b.getBoundingClientRect().height)')
            comprobar('Sin asignatura: cada entrega real tiene «Asignar asignatura» (44 px)', len(botones or []) == 3 and all(h >= 44 for h in botones), str(botones))

            # Asignarla desde ahí (guardando el nombre del curso): sale de la lista, y con ella la otra del mismo curso
            await ev('document.querySelector(\'[data-accion="asignar-de-canvas"]\').click(); 0')
            await A.esperar(500)
            await ev('''(f => { f.elements.asignatura.value = "asig-nueva-inv"; f.requestSubmit(); })(document.querySelector("#canvas-sin-asignatura form[data-formulario='asignar-asignatura']")); 0''')
            await esperar_hasta(A, 'document.activeElement.dataset.claveFoco === "leer-canvas"', 5000)
            bloque = await ev('document.querySelector("#canvas-sin-asignatura")?.innerText || ""') or ''
            asignadas = await ev('store.list("tasks").then(l => l.filter(t => t.asignatura === "asig-nueva-inv").map(t => t.titulo).sort())')
            comprobar('Sin asignatura: «Asignar» desde Estado de las fuentes la asigna (y las demás de ese curso, si se guarda el nombre) y salen de la lista',
                      asignadas == ['Entrega inventada pasada', 'Entrega inventada pendiente'] and '1 tarea de la última lectura sigue' in bloque
                      and 'Entrega inventada pendiente' not in bloque and await ev('document.activeElement.dataset.claveFoco') == 'leer-canvas',
                      f'{asignadas} | {bloque} | foco: {await ev("document.activeElement.dataset.claveFoco || document.activeElement.id")}')

            # Una tarea de prueba ya limpiada se nombra como tal y no se ofrece asignarla
            await ev('store.update("tasks", "t-desc", { fantasmaDelPanel: true })')
            await A.esperar(600)
            bloque = await ev('document.querySelector("#canvas-sin-asignatura")?.innerText || ""') or ''
            comprobar('Sin asignatura: una tarea de prueba ya limpiada se dice («tarea de prueba ya limpiada») y no tiene «Asignar»',
                      'tarea de prueba ya limpiada' in bloque and not await ev('!!document.querySelector(\'[data-accion="asignar-de-canvas"]\')'), bloque)
            errores = errores_canvas(A)
            comprobar('Sin asignatura: sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await conexion.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


async def probar_hace_cuanto_fuentes(nav, url=URL_PANEL, fecha_simulada=None):
    """Etapa 7a, parte 1: Estado de las fuentes dice la hora y cuánto hace («hoy a las 10:42 (hace 3 h)») en las filas
    de Excel (y prácticas), Canvas, carpetas y calendario, con una sola función, en la hora de Madrid y con el reloj
    simulado. Se pone al día cada minuto sin repintar (ni el foco ni la página se mueven: I-02). Datos inventados."""
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        A, conexion, contexto = await abrir_pestana_canvas(navegador_cdp, url, ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else [])
                                                           + [JS_BASE_DOS_DISPOSITIVOS, js_conector_google()])
        try:
            ev = lambda expresion: evaluar_o_nada(A, expresion)
            # Reglas, con la función compartida (marzo: hora de invierno, Madrid = UTC+1; julio: verano, UTC+2)
            casos = [('2030-03-10T09:42:00Z', '2030-03-10T09:41:40Z', 'hoy a las 10:41 (hace unos segundos)'),
                     ('2030-03-10T09:42:00Z', '2030-03-10T09:17:00Z', 'hoy a las 10:17 (hace 25 min)'),
                     ('2030-03-10T09:42:00Z', '2030-03-10T06:42:00Z', 'hoy a las 07:42 (hace 3 h)'),
                     ('2030-03-10T09:42:00Z', '2030-03-09T23:30:00Z', 'hoy a las 00:30 (hace 10 h)'),
                     ('2030-03-10T09:42:00Z', '2030-03-09T21:15:00Z', 'ayer a las 22:15'),
                     ('2030-03-10T09:42:00Z', '2030-03-06T10:00:00Z', 'hace 4 días'),
                     # A las 0:30 de Madrid lo de las 23:50 ya es «ayer», aunque en UTC sea el mismo día
                     ('2030-03-10T23:30:00Z', '2030-03-10T22:50:00Z', 'ayer a las 23:50'),
                     ('2030-07-10T08:42:00Z', '2030-07-10T05:42:00Z', 'hoy a las 07:42 (hace 3 h)')]
            obtenidos = []
            for ahora, momento, _ in casos:
                obtenidos.append(await ev(f'(() => {{ simularMomento("{ahora}"); return describirMomentoRelativo("{momento}"); }})()'))
            comprobar('Hace cuánto: «hace unos segundos», «hace N min», «hace N h», «ayer a las HH:MM» y «hace N días», en la hora de Madrid (con el día de Madrid y el cambio de hora)',
                      obtenidos == [esperado for _, _, esperado in casos], str(obtenidos))

            # Las filas de Estado de las fuentes, con el reloj simulado a las 10:42 de Madrid
            # (Si simularMomento no existe, con el código anterior, la página se pinta igual y las filas dicen lo de antes)
            await ev('''(async () => { if (typeof simularMomento === "function") simularMomento("2030-03-10T09:42:00Z");
                await guardarAjuste({ ultimaLecturaExcel: "2030-03-10T06:42:00Z", ultimaSyncCanvas: "2030-03-10T09:41:40Z",
                  nombreAlumnoExcel: "Alumno Inventado", ultimaLecturaPracticas: "2030-03-10T09:17:00Z", avisoPracticas: null,
                  carpetaAula: "Aula Inventada", carpetasRevisadasEl: "2030-03-09T21:15:00Z", calendarioPanelEl: "2030-03-06T10:00:00Z" });
                location.hash = "#estudios"; })()''')
            await abrir_subpestana_estudios(A, 'fuentes')
            await esperar_hasta(A, '!!document.querySelector("#texto-estado-calendario .momento-relativo")', 5000)
            await A.esperar(300)
            filas = await ev('''(() => { const t = (s) => (document.querySelector(s)?.textContent || "").replace(/\\s+/g, " ").trim();
                const fuentes = [...document.querySelectorAll("section[data-plegable='estado-fuentes'] .fuente")].map((f) => f.textContent.replace(/\\s+/g, " "));
                return { excel: fuentes[0] || "", canvas: fuentes[1] || "", practicas: t("#estado-practicas-fuentes"),
                  carpetas: t("#texto-estado-carpetas"), calendario: t("#texto-estado-calendario") }; })()''') or {}
            comprobar('Hace cuánto: el Excel dice «Leído hoy a las 07:42 (hace 3 h)» y sus prácticas «leídas hoy a las 10:17 (hace 25 min)»',
                      'Leído hoy a las 07:42 (hace 3 h). En claude.ai' in filas.get('excel', '') and filas.get('practicas') == 'Prácticas: leídas hoy a las 10:17 (hace 25 min).', str(filas))
            comprobar('Hace cuánto: Canvas dice «Leído hoy a las 10:41 (hace unos segundos)»',
                      'Leído hoy a las 10:41 (hace unos segundos). Se lee de tu calendario de Canvas' in filas.get('canvas', ''), filas.get('canvas', ''))
            comprobar('Hace cuánto: carpetas «Revisadas ayer a las 22:15» y calendario «Actualizado hace 4 días»',
                      filas.get('carpetas') == 'Revisadas ayer a las 22:15.' and filas.get('calendario', '').startswith('Actualizado hace 4 días. Se actualiza con'), str(filas))
            iguales = await ev('''(() => { const todas = [...document.querySelectorAll("section[data-plegable='estado-fuentes'] [data-momento-relativo]")];
                return todas.length === 5 && todas.every((e) => e.textContent === describirMomentoRelativo(e.dataset.momentoRelativo)); })()''')
            comprobar('Hace cuánto: las cinco salen de la misma función (describirMomentoRelativo)', iguales is True, str(iguales))

            # Cada minuto: pasan 5 min sin repintar; el reloj pone el texto al día sin mover la página ni el foco
            await ev('''(() => { document.body.style.minHeight = "4000px"; window.scrollTo(0, 300);
                document.querySelector('[data-accion="leer-canvas"]').focus({ preventScroll: true });
                document.querySelector("#texto-estado-carpetas").__mismoNodo = true; return 0; })()''')
            await A.esperar(300)
            antes = await ev('({ y: window.scrollY, foco: document.activeElement.dataset.claveFoco })') or {}
            await ev('momentoSimulado = "2030-03-10T09:47:00Z"; actualizarMomentosRelativos(); 0')
            despues = await ev('''(() => { const en = (s) => document.querySelector(`${s} [data-momento-relativo]`)?.textContent;
                const fuentes = document.querySelectorAll("section[data-plegable='estado-fuentes'] .fuente");
                return { y: window.scrollY, foco: document.activeElement.dataset.claveFoco,
                  mismo: document.querySelector("#texto-estado-carpetas").__mismoNodo === true, reloj: typeof relojMomentosRelativos === "number",
                  excel: fuentes[0].querySelector("[data-momento-relativo]").textContent,
                  canvas: fuentes[1].querySelector("[data-momento-relativo]").textContent }; })()''') or {}
            comprobar('Hace cuánto: cada minuto se pone al día («hace 3 h», «hace 5 min») sin repintar ni mover la página ni el foco (I-02)',
                      despues.get('reloj') is True and despues.get('mismo') is True and despues.get('y') == antes.get('y') == 300
                      and despues.get('foco') == antes.get('foco') == 'leer-canvas' and despues.get('excel') == 'hoy a las 07:42 (hace 3 h)'
                      and despues.get('canvas') == 'hoy a las 10:41 (hace 5 min)', f'{antes} → {despues}')

            # Y en cada repintado: al pasar la medianoche de Madrid, lo de hoy pasa a «ayer a las …»
            await ev('if (typeof simularMomento === "function") simularMomento("2030-03-10T23:05:00Z"); else programarRepintado(); 0')
            await esperar_hasta(A, 'document.querySelector("#texto-estado-carpetas")?.textContent.trim() === "Revisadas hace 2 días."', 3000)
            texto = await ev('''document.querySelector("section[data-plegable='estado-fuentes'] .fuente")?.textContent.replace(/\\s+/g, " ") || ""''') or ''
            carpetas = await ev('document.querySelector("#texto-estado-carpetas")?.textContent.trim()')
            comprobar('Hace cuánto: al repintar pasada la medianoche de Madrid, «Leído ayer a las 07:42» y las carpetas «hace 2 días»',
                      'Leído ayer a las 07:42. En claude.ai' in texto and carpetas == 'Revisadas hace 2 días.', f'{texto} | {carpetas}')
            await ev('if (typeof simularMomento === "function") simularMomento(null); 0')
            errores = errores_canvas(A)
            comprobar('Hace cuánto: sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await conexion.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


async def probar_quitar_todas_descartadas(nav, url=URL_PANEL, fecha_simulada=None):
    """Etapa 7a, parte 2: «Descartadas» es una tarjeta propia, plegada por defecto (se recuerda, como las demás), con
    «Quitar todas de la lista»: confirmación en la página con el número (sin confirm()), oculta solo las que se veían
    (ocultaEnDescartadas) y «Deshacer» las devuelve. Dos dispositivos: lo que el otro cambia mientras se confirma se
    respeta. Todo inventado."""
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [JS_BASE_DOS_DISPOSITIVOS]
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, guiones)
        conexion_b = None
        try:
            ev = lambda expresion, pestana=A: evaluar_o_nada(pestana, expresion)
            hoy = await ev('obtenerHoy()')
            F = dia_mas(hoy, 5)
            tarea = lambda id_, origen, titulo, **extra: {'id': id_, 'titulo': titulo, 'categoria': 'estudios', 'origen': origen, 'tipo': 'tarea',
                                                          'evaluable': False, 'hecha': False, 'pendienteDeApuntar': False, 'fecha': F, 'creada': hoy,
                                                          'asignaturaEnFuente': 'Curso Inventado', 'descartada': True, 'descartadaEl': hoy, **extra}
            tareas = [tarea('d1', 'excel', 'Descartada inventada uno'), tarea('d2', 'canvas', 'Descartada inventada dos'),
                      tarea('d3', 'excel', 'Descartada inventada tres'), tarea('d4', 'canvas', 'Descartada inventada cuatro'),
                      tarea('d5', 'excel', 'Descartada inventada ya oculta', ocultaEnDescartadas=True),
                      tarea('v1', 'excel', 'Tarea inventada viva', descartada=False)]
            await ev(f'''window.__latenciaMs = 1; window.__retrasoEventosMs = 5;
                window.__confirmUsado = false; window.confirm = () => {{ window.__confirmUsado = true; return true; }};
                (async () => {{ for (const t of {json.dumps(tareas, ensure_ascii=False)}) {{ const copia = {{ ...t, claveFuente: calcularClaveFuente(t.asignaturaEnFuente, t.titulo) }};
                    if (!copia.descartada) {{ delete copia.descartada; delete copia.descartadaEl; }} await store.set("tasks", t.id, copia); }}
                  location.hash = "#estudios"; }})()''')
            await A.esperar(900)
            await abrir_subpestana_estudios(A, 'tareas')
            tarjeta = await ev('''(t => t ? { plegada: t.classList.contains("tarjeta-plegada"), cuerpoOculto: t.querySelector(":scope > .tarjeta-cuerpo")?.hidden === true,
                titulo: t.querySelector("h2")?.textContent.trim(), dentroDeTareas: !!t.closest("[data-plegable=tareas-estudios]") } : null)(document.querySelector('section.tarjeta[data-plegable="descartadas"]'))''') or {}
            comprobar('Descartadas: tarjeta propia «Descartadas (4)», plegada por defecto',
                      tarjeta.get('plegada') is True and tarjeta.get('cuerpoOculto') is True and tarjeta.get('titulo') == 'Descartadas (4)'
                      and tarjeta.get('dentroDeTareas') is False, str(tarjeta))

            # Se despliega y se recuerda (en este dispositivo, como las demás): al recargar sigue abierta
            await ev('document.querySelector(\'[data-clave-foco="plegar-descartadas"]\').click(); 0')
            await A.esperar(200)
            await ev('location.reload(); 0')
            await esperar_panel_listo(A, url)
            await ev(f'''window.__latenciaMs = 1; window.__retrasoEventosMs = 5;
                window.__confirmUsado = false; window.confirm = () => {{ window.__confirmUsado = true; return true; }}; location.hash = "#estudios"; 0''')
            await abrir_subpestana_estudios(A, 'tareas')
            await esperar_hasta(A, '!!document.querySelector(\'section[data-plegable="descartadas"]\')', 5000)
            await A.esperar(400)
            abierta = await ev('''(t => t && !t.classList.contains("tarjeta-plegada"))(document.querySelector('section[data-plegable="descartadas"]'))''')
            boton = await ev('''(b => b ? { texto: b.textContent.trim(), alto: b.getBoundingClientRect().height } : null)(document.querySelector('[data-accion="quitar-todas-descartadas"]'))''') or {}
            comprobar('Descartadas: abierta a mano, sigue abierta al recargar; «Quitar todas de la lista» (44 px)',
                      abierta is True and boton.get('texto') == 'Quitar todas de la lista' and boton.get('alto', 0) >= 44, f'{abierta} · {boton}')

            # «Cancelar» no cambia nada
            await ev('document.querySelector(\'[data-accion="quitar-todas-descartadas"]\')?.click(); 0')
            await A.esperar(300)
            dialogo = await ev('''({ abierto: document.querySelector("#dialogo").open, texto: document.querySelector("#dialogo-texto").textContent,
                detalle: document.querySelector("#dialogo-detalle").innerText, aceptar: document.querySelector('#dialogo-botones [data-indice="0"]')?.textContent })''') or {}
            comprobar('Quitar todas: confirmación en la página con el número y la lista (sin confirm())',
                      dialogo.get('abierto') is True and 'Se quitarán 4 descartadas de la lista' in dialogo.get('texto', '') and 'Ver ocultas' in dialogo.get('texto', '')
                      and 'Se quitan (4)' in dialogo.get('detalle', '') and 'Descartada inventada cuatro' in dialogo.get('detalle', '')
                      and 'ya oculta' not in dialogo.get('detalle', '') and dialogo.get('aceptar') == 'Quitar 4 de la lista'
                      and await ev('window.__confirmUsado') is False, str(dialogo))
            await ev('document.querySelector(\'#dialogo-botones [data-indice="-1"]\')?.click(); 0')
            await A.esperar(400)
            ocultas = lambda pestana=A: ev('store.list("tasks").then(l => l.filter(t => t.ocultaEnDescartadas).map(t => t.id).sort())', pestana)
            comprobar('Quitar todas: «Cancelar» no cambia nada', await ocultas() == ['d5'] and await ev('document.querySelector("#titulo-descartadas")?.textContent.trim()') == 'Descartadas (4)',
                      str(await ocultas()))

            # El otro dispositivo, mientras A confirma: recupera d1 y descarta otra (d6, que A no ha visto)
            pestana_b, conexion_b = await abrir_otra_pestana(navegador_cdp, contexto, url + '#estudios', guiones)
            await esperar_panel_listo(pestana_b, url)
            await ev('window.__latenciaMs = 1; window.__retrasoEventosMs = 5; location.hash = "#estudios"; 0', pestana_b)
            await pestana_b.esperar(800)
            await abrir_subpestana_estudios(pestana_b, 'tareas')
            await ev('document.querySelector(\'[data-accion="quitar-todas-descartadas"]\')?.click(); 0')
            await A.esperar(300)
            await ev(f'''(async () => {{ await recuperarTarea("d1");
                await store.set("tasks", "d6", {{ ...{json.dumps(tarea('d6', 'canvas', 'Descartada inventada seis'), ensure_ascii=False)}, claveFuente: "clave-d6" }}); }})()''', pestana_b)
            await A.esperar(600)
            await ev('document.querySelector(\'#dialogo-botones [data-indice="0"]\')?.click(); 0')
            await esperar_hasta(A, 'document.querySelector("#notificacion-texto").textContent.includes("quitada")', 5000)
            aviso = await ev('document.querySelector("#notificacion-texto").textContent') or ''
            await A.esperar(600)
            d1 = await ev('store.get("tasks", "d1")') or {}
            await pestana_b.esperar(400)
            en_b = await ev('''({ titulo: document.querySelector("#titulo-descartadas")?.textContent.trim(),
                lista: document.querySelector("[data-lista=tareas-descartadas]")?.innerText || "",
                ver: document.querySelector('[data-accion="ver-ocultas"]')?.textContent.trim() })''', pestana_b) or {}
            comprobar('Quitar todas: oculta solo las que se veían y siguen descartadas (3); la recuperada en el otro dispositivo no se toca y la nueva sigue en la lista',
                      await ocultas() == ['d2', 'd3', 'd4', 'd5'] and not d1.get('descartada') and 'ocultaEnDescartadas' not in d1
                      and aviso.startswith('3 descartadas quitadas de la lista') and await ev('document.querySelector("#notificacion-accion").textContent') == 'Deshacer',
                      f'{await ocultas()} · d1={d1.get("descartada")},{d1.get("ocultaEnDescartadas")} · {aviso}')
            comprobar('Quitar todas: el otro dispositivo lo ve («Descartadas (1)» con la nueva y «Ver ocultas (4)»)',
                      en_b.get('titulo') == 'Descartadas (1)' and 'Descartada inventada seis' in en_b.get('lista', '') and en_b.get('ver') == 'Ver ocultas (4)', str(en_b))
            foco = await ev('document.activeElement.dataset.claveFoco || document.activeElement.dataset.accion || document.activeElement.id')
            comprobar('Quitar todas: el foco va a «Ver ocultas»', foco == 'ver-ocultas', str(foco))

            # «Deshacer»: vuelven las tres (la que el otro dispositivo ya devolvió no cuenta dos veces); d5 sigue oculta
            await ev('cambiarDescartadaOculta("d3", false)', pestana_b)
            await A.esperar(500)
            await ev('document.querySelector("#notificacion-accion").click(); 0')
            await esperar_hasta(A, 'document.querySelector("#notificacion-texto").textContent.includes("vuelto")', 5000)
            aviso = await ev('document.querySelector("#notificacion-texto").textContent') or ''
            await pestana_b.esperar(600)
            titulo_b = await ev('document.querySelector("#titulo-descartadas")?.textContent.trim()', pestana_b)
            comprobar('Quitar todas: «Deshacer» las devuelve (2 más la que devolvió el otro) y no toca la que ya estaba oculta; el otro dispositivo lo ve',
                      await ocultas() == ['d5'] and aviso.startswith('2 han vuelto a Descartadas') and titulo_b == 'Descartadas (4)',
                      f'{await ocultas()} · {aviso} · B: {titulo_b}')
            comprobar('Quitar todas: sin confirm() del navegador', await ev('window.__confirmUsado') is False)
            errores = errores_canvas(A) + errores_canvas(pestana_b)
            comprobar('Quitar todas: sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await conexion_a.close()
            if conexion_b:
                await conexion_b.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


async def probar_calendario_sin_lo_de_canvas(nav, url=URL_PANEL, fecha_simulada=None):
    """Revisión de la versión 15, parte 4 (1a sobre la unión): una tarea del Excel unida a una entrega de Canvas real no
    se envía al calendario «Panel de tareas» (su evento, si existía, se borra con el mecanismo normal) y Estado de las
    fuentes lo cuenta. Si la «pareja» es un evento del propio panel (fantasma), se envía igual. Todo inventado."""
    ev_nav = lambda expresion: evaluar_o_nada(nav, expresion)
    hoy = '2030-03-10'
    ev_panel = lambda id_, clave, fecha='2030-03-12': {'eventoId': id_, 'clave': clave, 'titulo': 'X', 'fecha': fecha, 'diaCompleto': True, 'creado': '2030-03-01T10:00:00Z'}
    deseados = [{'clave': 'tarea:x1', 'descripcion': 'panel-tareas:tarea:x1', 'titulo': 'X', 'fecha': '2030-03-12', 'parejaEnCanvas': 'ev-canvas-real'},
                {'clave': 'tarea:x2', 'descripcion': 'panel-tareas:tarea:x2', 'titulo': 'X', 'fecha': '2030-03-12', 'parejaEnCanvas': 'ev-panel-x3'},
                {'clave': 'tarea:x4', 'descripcion': 'panel-tareas:tarea:x4', 'titulo': 'Nueva', 'fecha': '2030-03-13', 'parejaEnCanvas': 'otra-canvas'},
                {'clave': 'tarea:x5', 'descripcion': 'panel-tareas:tarea:x5', 'titulo': 'Sola', 'fecha': '2030-03-14'}]
    existentes = [ev_panel('ev-panel-x1', 'tarea:x1'), ev_panel('ev-panel-x2', 'tarea:x2'), ev_panel('ev-panel-x3', 'tarea:x3')]
    plan = await ev_nav(f'planificarCalendario({{ deseados: {json.dumps(deseados)}, existentes: {json.dumps(existentes)}, tareasLeidas: true, hoy: "{hoy}" }})') or {}
    ops = sorted(f"{o['accion']}:{o.get('clave')}" for o in plan.get('operaciones') or [])
    comprobar('Calendario (Canvas): la del Excel unida a una entrega de Canvas real no se envía y su evento se borra; con una pareja que es un evento del panel (fantasma), se envía igual',
              plan.get('yaEnCanvas') == 2 and ops == ['borrar:tarea:x1', 'borrar:tarea:x3', 'crear:tarea:x5'], f'{ops} {plan.get("yaEnCanvas")}')
    t = lambda id_, origen, **extra: {'id': id_, 'titulo': f'Tarea {id_}', 'categoria': 'estudios', 'origen': origen, 'asignatura': 'a', 'fecha': '2030-03-12',
                                      'hecha': False, 'tipo': 'tarea', 'evaluable': False, 'pendienteDeApuntar': False, **extra}
    tareas = [t('x1', 'excel'), t('x2', 'excel'), t('x3', 'excel'), t('x4', 'excel'),
              t('c1', 'canvas', unidaA='x1', idFuente='ev-1'), t('c2', 'canvas', unidaA='x2', idFuente='ev-2', hecha=True),
              t('c3', 'canvas', unidaA='x3', idFuente='ev-3', descartada=True), t('c4', 'canvas', unidaA='x4', idFuente='ev-4', yaNoEstaEnFuente=True)]
    parejas = await ev_nav(f'eventosDeseadosDelCalendario({{ tasks: {json.dumps(tareas)} }}, "{hoy}").map(d => d.clave + "=" + (d.parejaEnCanvas || "-"))')
    comprobar('Calendario (Canvas): cuenta la pareja de Canvas aunque esté hecha o descartada; si ya no está en Canvas, no',
              parejas == ['tarea:x1=ev-1', 'tarea:x2=ev-2', 'tarea:x3=ev-3', 'tarea:x4=-'], str(parejas))

    # De punta a punta con el conector simulado: solo se escribe en «Panel de tareas» y se cuenta en Estado de las fuentes
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [JS_BASE_DOS_DISPOSITIVOS, js_conector_google()]
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, guiones)
        try:
            ev = lambda expresion: evaluar_o_nada(A, expresion)
            hoy = await ev('obtenerHoy()')
            F = dia_mas(hoy, 3)
            tareas = [{**t('x1', 'excel'), 'fecha': F}, {**t('x2', 'excel'), 'fecha': F}, {**t('c1', 'canvas', unidaA='x1', idFuente='ev-canvas-real'), 'fecha': F}]
            panel = [{'id': 'ev-panel-x1', 'summary': 'Tarea x1', 'description': 'panel-tareas:tarea:x1', 'start': {'date': F}, 'end': {'date': dia_mas(F, 1)},
                      'status': 'confirmed', 'created': '2026-11-01T10:00:00Z'}]
            await ev(f'''window.__latenciaMs = 1; window.__retrasoEventosMs = 5; window.__google.panel = {json.dumps(panel)};
                Promise.all({json.dumps(tareas)}.map(t => store.set("tasks", t.id, t))).then(() => {{ location.hash = "#estudios"; }})''')
            await A.esperar(800)
            await abrir_subpestana_estudios(A, 'fuentes')
            await ev('window.__google.llamadas = []')
            r = await ev('actualizarCalendarioDelPanel().then(r => ({ ok: r.ok, creados: r.creados, borrados: r.borrados, yaEnCanvas: r.yaEnCanvas }))') or {}
            await A.esperar(700)
            en_panel = await ev('(window.__google.panel || []).map(e => e.description).sort()')
            escrituras = await ev('window.__google.llamadas.filter(l => /create|update|delete/.test(l.herramienta)).map(l => l.entrada.calendarId)') or []
            fila = await ev('document.querySelector("#calendario-ya-en-canvas")?.textContent || ""') or ''
            comprobar('Calendario (Canvas): de punta a punta, el evento de la tarea que ya está en Canvas se borra, la otra se crea, solo en «Panel de tareas», y Estado de las fuentes lo cuenta',
                      r.get('ok') is True and r.get('borrados') == 1 and r.get('creados') == 1 and r.get('yaEnCanvas') == 1
                      and en_panel == ['panel-tareas:tarea:x2'] and escrituras and all(c == 'panel@ejemplo.test' for c in escrituras)
                      and fila == '1 no se envía porque ya está en tu calendario de Canvas.', f'{r} {en_panel} {escrituras} {fila}')
        finally:
            await conexion_a.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


async def probar_sincronizar_ahora_con_canvas(nav, url=URL_PANEL, fecha_simulada=None):
    """«Sincronizar ahora» lee la Agenda (y las prácticas) y después Canvas, con un solo aviso de las dos partes; si
    una falla, su motivo va en el aviso y la otra se guarda igual; sin el Excel configurado, lee Canvas."""
    base, conector_excel = await leer_simulados_6b(nav)
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [base, conector_excel, js_conector_google()]
        A, conexion, contexto = await abrir_pestana_canvas(navegador_cdp, url, guiones)
        try:
            ajuste = lambda campo: A.evaluar(f'leerAjustes().then(a => a.{campo} || null)')
            de_canvas = 'store.list("tasks").then(l => l.filter(t => t.origen === "canvas").map(t => t.titulo).sort())'
            await A.evaluar('guardarAjuste({ nombreExcel: "Espacio de prueba 2026" })')

            # 1) Las dos fuentes van bien: un aviso con las dos partes, Excel primero
            aviso = await pulsar_sincronizar_ahora(A)
            comprobar('Sincronizar ahora (6c): un solo aviso con el Excel y después Canvas',
                      aviso.startswith('Excel:') and 'Canvas: ' in aviso and aviso.index('Excel:') < aviso.index('Canvas:'), aviso)
            comprobar('Sincronizar ahora (6c): lee la Agenda con Microsoft 365 y Canvas con Google Calendar, y apunta las dos lecturas',
                      await A.evaluar('window.__mcp.llamadas.some(l => l.herramienta === "read_resource")')
                      and await A.evaluar('window.__google.llamadas.some(l => l.herramienta === "list_events")')
                      and bool(await ajuste('ultimaLecturaExcel')) and bool(await ajuste('ultimaSyncCanvas'))
                      and 'Práctica Uno' in (await A.evaluar(de_canvas) or []), aviso)

            # 2) Canvas falla: la Agenda se guarda igual y el motivo de Canvas va en el aviso
            excel_antes = await ajuste('ultimaLecturaExcel')
            await A.evaluar('window.__google.fallo = "needs_reauth"')
            await A.esperar(50)
            aviso = await pulsar_sincronizar_ahora(A)
            comprobar('Sincronizar ahora (6c): si Canvas falla, la Agenda se lee y se guarda, y el aviso dice por qué falló Canvas',
                      aviso.startswith('Excel:') and 'Canvas: Hay que volver a conectar Google Calendar' in aviso
                      and (await ajuste('ultimaLecturaExcel') or '') > (excel_antes or ''), aviso)

            # 3) La Agenda falla: Canvas se lee igualmente
            await A.evaluar('''window.__google.fallo = null; window.__mcp.fallos = [{ code: "needs_reauth" }];
                window.__google.paginas = [[{ id: "_ccc1", summary: "Entrega Nueva Inventada [Curso inventado]", start: { date: "2026-12-01" }, status: "confirmed" }]]; 0''')
            canvas_antes = await ajuste('ultimaSyncCanvas')
            aviso = await pulsar_sincronizar_ahora(A)
            comprobar('Sincronizar ahora (6c): si la Agenda falla, Canvas se lee igualmente (y el aviso dice por qué falló el Excel)',
                      'Excel: Hay que volver a conectar Microsoft 365' in aviso and 'Canvas: ' in aviso
                      and 'Entrega Nueva Inventada' in (await A.evaluar(de_canvas) or []) and (await ajuste('ultimaSyncCanvas') or '') > (canvas_antes or ''), aviso)

            # 4) Sin el Excel configurado: lee Canvas, dice qué falta del Excel y no lleva a «Pegar filas»
            await A.evaluar('guardarAjuste({ nombreExcel: null }).then(() => { location.hash = "#hoy"; })')
            await A.esperar(500)
            llamadas_excel = await A.evaluar('window.__mcp.llamadas.length')
            aviso = await pulsar_sincronizar_ahora(A)
            await A.esperar(400)
            comprobar('Sincronizar ahora (6c): sin el nombre del Excel lee Canvas, dice dónde poner el nombre y se queda en la página',
                      'Excel: Falta el nombre del fichero del Excel: escríbelo en Ajustes › Fuentes y copias.' in aviso and 'Canvas: ' in aviso
                      and await A.evaluar('location.hash') == '#hoy' and await A.evaluar('window.__mcp.llamadas.length') == llamadas_excel, aviso)
            errores = errores_canvas(A)
            comprobar('Sincronizar ahora (6c): sin errores de JavaScript', not [e for e in errores if 'No se ha podido' not in str(e)], str(errores[:3]))
        finally:
            await conexion.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


async def probar_estado_fuentes_canvas(nav, url=URL_PANEL, fecha_simulada=None):
    """Estado de las fuentes › Canvas: texto nuevo, «Leer Canvas ahora» (con el conector), «Subir el .ics» como
    alternativa y el motivo de la última lectura fallida en naranja con icono, también con la tarjeta plegada."""
    base = await leer_base_simulada(nav)
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [base, js_conector_google()]
        A, conexion, contexto = await abrir_pestana_canvas(navegador_cdp, url, guiones)
        try:
            await A.evaluar('location.hash = "#estudios"')
            await A.esperar(800)
            await abrir_subpestana_estudios(A, 'fuentes')
            fila = lambda: A.evaluar('''(t => t ? [...t.querySelectorAll(".fuente")].find(f => f.textContent.includes("Canvas") && !f.textContent.includes("Google Calendar</strong>"))?.innerText.replace(/\\s+/g, " ") || "" : "")
                (document.querySelector("[aria-labelledby=titulo-fuentes]"))''')
            texto = await fila()
            comprobar('Estado de las fuentes (6c): Canvas dice que se lee de Google Calendar (solo entregas con fecha, sin notas) y tiene «Leer Canvas ahora» y «Subir el .ics de Canvas»',
                      'Se lee de tu calendario de Canvas en Google Calendar; solo entregas con fecha, sin notas' in texto
                      and await A.evaluar('!!document.querySelector(\'[data-accion="leer-canvas"]\') && !!document.querySelector(\'[data-accion="subir-ics"]\')'), texto)

            # «Leer Canvas ahora» lee con el conector y sincroniza
            await A.evaluar('document.querySelector("#notificacion-texto").textContent = ""; document.querySelector(\'[data-accion="leer-canvas"]\')?.click(); 0')
            await esperar_hasta(A, 'document.querySelector("#notificacion-texto").textContent !== ""', 10000)
            aviso = await A.evaluar('document.querySelector("#notificacion-texto").textContent')
            await A.esperar(600)
            comprobar('Estado de las fuentes (6c): «Leer Canvas ahora» lee Canvas de Google Calendar, crea sus tareas y lo apunta',
                      aviso.startswith('Canvas:') and await A.evaluar('store.list("tasks").then(l => l.some(t => t.origen === "canvas" && t.titulo === "Práctica Uno"))')
                      and 'Leído hoy' in await fila() and '(a mano)' not in await fila(), aviso)

            # Si falla, el motivo se ve en naranja con icono y en la cabecera de la tarjeta plegada
            await A.evaluar('window.__google.fallo = "needs_reauth"; document.querySelector(\'[data-accion="leer-canvas"]\')?.click(); 0')
            await A.esperar(1200)
            motivo = await evaluar_o_nada(A, '''(p => p && p.getClientRects().length > 0 ? { texto: p.innerText.trim(), icono: !!p.querySelector("svg"),
                naranja: getComputedStyle(p).color === (e => (e.style.color = "var(--naranja-texto)", getComputedStyle(e).color))(document.body.appendChild(document.createElement("i"))) } : null)
                (document.querySelector("#estado-canvas-fuentes"))''')
            comprobar('Estado de las fuentes (6c): la última lectura de Canvas fallida deja su motivo en naranja con icono',
                      bool(motivo) and motivo['icono'] and motivo['naranja'] and 'Hay que volver a conectar Google Calendar' in motivo['texto'], str(motivo))
            await A.evaluar(f'{js_tarjeta("estado-fuentes")}?.querySelector(".boton-plegar")?.click()')
            await A.esperar(300)
            plegada = await estado_tarjeta(A, 'estado-fuentes')
            comprobar('Estado de las fuentes (6c): plegada, su cabecera avisa «Falló la lectura de Canvas»',
                      plegada.get('expandida') == 'false' and 'Falló la lectura de Canvas' in plegada.get('cabecera', ''), plegada.get('cabecera'))
            await A.evaluar(f'{js_tarjeta("estado-fuentes")}?.querySelector(".boton-plegar")?.click()')

            # Una lectura buena quita el aviso
            await A.evaluar('window.__google.fallo = null; document.querySelector(\'[data-accion="leer-canvas"]\')?.click(); 0')
            await A.esperar(1200)
            comprobar('Estado de las fuentes (6c): una lectura buena quita el aviso de Canvas',
                      not await A.evaluar('!!document.querySelector("#estado-canvas-fuentes")') and await A.evaluar('leerAjustes().then(a => a.avisoCanvas ?? null)') is None)
            errores = [e for e in errores_canvas(A) if 'No se ha podido' not in str(e)]
            comprobar('Estado de las fuentes (6c): sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await conexion.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)

    # Sin claude.ai (este navegador, sin conector): explica por qué no se puede y recuerda el .ics
    await nav.evaluar('location.hash = "#estudios"')
    await nav.esperar(700)
    await abrir_subpestana_estudios(nav, 'fuentes')
    await nav.evaluar('document.querySelector("#notificacion-texto").textContent = ""; document.querySelector(\'[data-accion="leer-canvas"]\')?.click(); 0')
    await nav.esperar(600)
    aviso = await nav.evaluar('document.querySelector("#notificacion-texto").textContent')
    comprobar('Estado de las fuentes (6c): sin conector, «Leer Canvas ahora» explica por qué y recuerda subir el .ics', 'sube el .ics de Canvas' in aviso, aviso)
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(400)

async def probar_ajuste_calendario_canvas(nav, url=URL_PANEL):
    """Ajustes › Fuentes y copias: «Calendario de Canvas en Google Calendar» (opcional), guardado campo a campo, y el
    lector lo usa para elegir entre varios calendarios. Todos los nombres son inventados."""
    await nav.evaluar('location.hash = "#ajustes/fuentes"')
    await nav.esperar(700)
    campo = await evaluar_o_nada(nav, '''(c => c ? { etiqueta: document.querySelector('label[for="' + c.id + '"]')?.textContent.trim(),
        ayuda: document.getElementById(c.getAttribute("aria-describedby"))?.textContent || "", valor: c.value } : null)
        (document.querySelector('#form-enlaces [name="calendarioCanvas"]'))''')
    comprobar('Ajustes (6c): campo «Calendario de Canvas en Google Calendar» con su ayuda («Mejor el nombre…»; vacío = el único con «Canvas»)',
              bool(campo) and campo['etiqueta'] == 'Calendario de Canvas en Google Calendar (opcional)'
              and 'Mejor el nombre del calendario, tal como sale en Google Calendar' in campo['ayuda'] and '«Canvas»' in campo['ayuda'], str(campo))
    # Campo a campo: al guardar solo se escribe lo que se ha cambiado
    await nav.evaluar('window.__cambiosGuardados = []; window.__guardarAjusteReal = guardarAjuste; '
                      'guardarAjuste = (cambios) => { window.__cambiosGuardados.push(cambios); return window.__guardarAjusteReal(cambios); }')
    await evaluar_o_nada(nav, '(c => { c.value = "Calendario inventado de Canvas"; })(document.querySelector(\'#form-enlaces [name="calendarioCanvas"]\'))')
    await nav.evaluar('document.querySelector("#form-enlaces").requestSubmit()')
    await nav.esperar(600)
    guardados = await nav.evaluar('window.__cambiosGuardados')
    await nav.evaluar('guardarAjuste = window.__guardarAjusteReal')
    comprobar('Ajustes (6c): se guarda campo a campo (solo calendarioCanvas) y queda en los ajustes',
              guardados == [{'calendarioCanvas': 'Calendario inventado de Canvas'}]
              and await nav.evaluar('leerAjustes().then(a => a.calendarioCanvas || null)') == 'Calendario inventado de Canvas', json.dumps(guardados, ensure_ascii=False))
    await nav.esperar(300)
    comprobar('Ajustes (6c): al volver a pintar, el campo enseña lo guardado',
              await evaluar_o_nada(nav, 'document.querySelector(\'#form-enlaces [name="calendarioCanvas"]\')?.value') == 'Calendario inventado de Canvas')
    await nav.evaluar('guardarAjuste({ calendarioCanvas: null }).then(() => { location.hash = "#hoy"; })')
    await nav.esperar(400)

    # El lector usa el ajuste: con dos calendarios de Canvas, el que dice Ajustes (y vacío, explica que hay varios)
    base = await leer_base_simulada(nav)
    calendarios = [{'id': 'uno@import.calendar.test', 'summary': 'Canvas Inventado Uno'}, {'id': 'dos@import.calendar.test', 'summary': 'Canvas Inventado Dos'}]
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        A, conexion, contexto = await abrir_pestana_canvas(navegador_cdp, url, [base, js_conector_google(calendarios=calendarios)])
        try:
            r = await A.evaluar('fuentes.leerCanvas()') or {}
            comprobar('Ajustes (6c): sin calendario puesto y con dos de Canvas, no elige ninguno y pide escribirlo en Ajustes',
                      r.get('ok') is False and 'varios' in (r.get('motivo') or ''), str(r))
            await A.evaluar('location.hash = "#ajustes/fuentes"')
            await A.esperar(700)
            await evaluar_o_nada(A, '(c => { c.value = "canvas inventado DOS"; })(document.querySelector(\'#form-enlaces [name="calendarioCanvas"]\'))')
            await A.evaluar('document.querySelector("#form-enlaces").requestSubmit()')
            await A.esperar(800)
            await A.evaluar('window.__google.llamadas = []')
            r = await A.evaluar('fuentes.leerCanvas()') or {}
            elegido = await A.evaluar('window.__google.llamadas.find(l => l.herramienta === "list_events")?.entrada.calendarId || null')
            comprobar('Ajustes (6c): con el nombre escrito en Ajustes, el lector lee ese calendario', r.get('ok') is True and elegido == 'dos@import.calendar.test', f'{r.get("ok")} {elegido}')
        finally:
            await conexion.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)

# ---------------------------------------------------------------------------
# Etapa 6d: carpetas del aula (OneDrive). Todo inventado: carpeta, usuario, ids y rutas.
# ---------------------------------------------------------------------------

CARPETA_AULA_INVENTADA = 'Aula Inventada 2030'


def archivo_inventado(numero, ruta, modificado='2026-11-01T10:00:00Z', id_archivo=None):
    """Un archivo de la carpeta del aula inventada: (id, ruta relativa, fecha)."""
    return {'id': id_archivo or f'ID-ARCHIVO-{numero:04d}', 'ruta': ruta, 'modificado': modificado}


def js_conector_carpetas(archivos, carpeta=CARPETA_AULA_INVENTADA):
    """Conector de Microsoft 365 simulado para las carpetas: sharepoint_search con folderName responde por páginas
    (limit, offset) con la forma real: un objeto JSON por archivo y, al final, { moreResults, nextOffset, totalResultCount }.
    Cada archivo trae, como el de verdad, un webUrl con un usuario (inventado) y texto en content y summary, que el
    panel no debe guardar. window.__carpetas permite cambiar archivos, fallar una página o mentir en el total.
    Como el de verdad (I-11), con window.__carpetas.crudo el offset es un índice EN BRUTO: cada posición es un archivo
    (su número en la lista) o -1 (algo que la búsqueda no devuelve). Una página mira «ventana» posiciones (por defecto,
    el limit) desde offset y devuelve solo los archivos: puede llegar corta o vacía, y nextOffset = offset + ventana.
    «totales» da el totalResultCount de cada llamada, en orden (cambia mientras se pagina), y «sinTotalAlFinal» lo
    quita de la última página. «fallarLlamada» hace fallar la llamada número N (desde 0, contando desde que se vacía
    «llamadas») y «atascar» devuelve un nextOffset que no avanza. «ocultosSinFecha» (ids) son archivos que la búsqueda
    SIN afterDateTime no devuelve (ni cuenta en el total) y con afterDateTime sí, como los dos .txt de la raíz del 10 nov.
    «reducidoConHora» (ids) son archivos que NO salen si afterDateTime lleva una hora distinta de las 00:00:00, como
    pasó el 11 nov con «2026-10-27T18:53:59.022Z» (19 o 26 resultados en vez de 27); a medianoche salen.
    Índice que pierde archivos (I-22, como el de verdad): «ocultosAlIndice» (ids) no salen en NINGUNA búsqueda, con o
    sin fecha, y «perderAlAzar» (de 0 a 1) quita en cada llamada esa parte de los archivos, distinta en cada llamada pero
    siempre igual para la misma semilla («semilla»). El total sigue contándolos, como el de verdad.
    read_resource sobre una carpeta (I-22): «file:///unidad-inventada/{carpeta del aula}/{resto}» devuelve el listado
    de esa carpeta (sus archivos de «archivos», también los ocultos al índice, y sus subcarpetas) con la forma real:
    «nombre (file, N bytes) file:///unidad-inventada/{id}», en páginas de «listadoPorPagina» (200) con una línea final
    «Note: …startPage=N» si hay más. «listadoSeguido» lo junta en un solo texto sin separador (como llega a veces);
    si no, un bloque por elemento. Una carpeta que no existe da el error NOT_FOUND; «listadoFalla» (true o lista de
    carpetas relativas) da un error upstream_error. Cada llamada se apunta en «listados».
    Como el real (I-22, 14 nov), acepta la ruta de la uri sin codificar y codificada (%20, %C3%…). Modos para imitar lo
    que pudo fallar en el panel: «listadoRechazaSinCodificar» rechaza (invalid_arguments) una uri con espacios o tildes
    sin codificar, como podría hacer el puente del Artifact; «listadoComoRecurso» devuelve el texto en bloques
    { type: "resource", resource: { text } }; «unidadEnListado» escribe otra unidad en las direcciones del listado;
    «listadoIlegible» devuelve un texto sin ningún elemento; y «sinUri» quita la uri de los resultados de la búsqueda.
    Con la v34 (I-22): «listadoPayloadPrimerBloque» pone en payload solo el primer bloque (un bloque por elemento), como
    podría hacer el puente; «listadoRepiteUri» repite la uri pedida al principio de la respuesta; «listadoSinIds» (ids)
    son archivos que el listado deja fuera aunque estén (un listado incompleto); y «carpetasNoEncontradas» (carpetas
    relativas) dan NOT_FOUND aunque existan."""
    return f'''
(() => {{
  window.__carpetas = {{ llamadas: [], listados: [], archivos: {json.dumps(archivos, ensure_ascii=False)}, fallarPagina: null, totalDeMas: 0,
    repetir: null, raizDeVerdad: {json.dumps(carpeta, ensure_ascii=False)} }};
  const carpetaDe = (ruta) => ruta.split("/").slice(0, -1).join("/");
  // Un número de 0 a 1 que depende solo del texto (FNV-1a): la pérdida «al azar» es siempre la misma con la misma semilla
  const azar = (texto) => {{ let v = 2166136261; for (const ch of texto) {{ v ^= ch.codePointAt(0); v = Math.imul(v, 16777619) >>> 0; }} return v / 4294967296; }};
  const listar = (entrada) => {{
    const c = window.__carpetas;
    c.listados.push(JSON.parse(JSON.stringify(entrada)));
    const cruda = entrada.uri.slice("file:///unidad-inventada/".length);
    if (c.listadoRechazaSinCodificar && /[\\s\u0080-\uffff]/.test(cruda)) {{ const e = new Error("invalid uri"); e.code = "invalid_arguments"; throw e; }}
    const ruta = cruda.split("/").map((t) => {{ try {{ return decodeURIComponent(t); }} catch {{ return t; }} }}).join("/");
    const raiz = c.raizDeVerdad;
    const dentro = ruta === raiz ? "" : ruta.startsWith(raiz + "/") ? ruta.slice(raiz.length + 1) : null;
    if (c.listadoFalla === true || (Array.isArray(c.listadoFalla) && c.listadoFalla.includes(dentro))) {{ const e = new Error("fallo"); e.code = "upstream_error"; throw e; }}
    const existe = dentro === "" || (dentro !== null && c.archivos.some((a) => carpetaDe(a.ruta) === dentro || carpetaDe(a.ruta).startsWith(dentro + "/")));
    if (!existe || (c.carpetasNoEncontradas || []).includes(dentro)) {{ const e = new Error("NOT_FOUND: OneDrive item not found at path"); e.code = "NOT_FOUND"; throw e; }}
    const directo = c.archivos.filter((a) => carpetaDe(a.ruta) === dentro && !(c.listadoSinIds || []).includes(a.id));
    const subcarpetas = [...new Set(c.archivos.map((a) => carpetaDe(a.ruta)).filter((r) => dentro === "" ? r : r.startsWith(dentro + "/"))
      .map((r) => (dentro === "" ? r : r.slice(dentro.length + 1)).split("/")[0]).filter(Boolean))];
    const unidad = c.unidadEnListado || "unidad-inventada";
    const elementos = [...subcarpetas.map((n) => `${{n}} (folder, 0 bytes) file:///${{unidad}}/CARPETA-${{Math.floor(azar(dentro + "/" + n) * 1e8)}}`),
      ...directo.map((a) => `${{a.nombre || a.ruta.split("/").pop()}} (file, 1234 bytes) file:///${{unidad}}/${{a.id}}`)];
    const eco = c.listadoRepiteUri ? [`Contents of ${{entrada.uri}}:`] : [];
    if (c.listadoIlegible) return {{ content: [{{ type: "text", text: [...eco, "Listado no disponible"].join(" ") }}] }};
    const porPagina = c.listadoPorPagina || 200, pagina = entrada.startPage || 1;
    const trozo = elementos.slice((pagina - 1) * porPagina, pagina * porPagina);
    const nota = pagina * porPagina < elementos.length ? [`Note: there are more items; call read_resource again with startPage=${{pagina + 1}}`] : [];
    const bloques = [...eco, ...(c.listadoSeguido ? [trozo.join("") + (nota.length ? "\\n" + nota[0] : "")] : [...trozo, ...nota])];
    if (c.listadoComoRecurso) return {{ content: bloques.map((text) => ({{ type: "resource", resource: {{ uri: entrada.uri, mimeType: "text/plain", text }} }})) }};
    if (c.listadoPayloadPrimerBloque) return {{ payload: bloques[0], content: bloques.map((text) => ({{ type: "text", text }})) }};
    return {{ content: bloques.map((text) => ({{ type: "text", text }})) }};
  }};
  const antes = window.claude.use;
  let otro = null;
  const objeto = (a) => {{ const partes = a.ruta.split("/"); return {{
    ...(window.__carpetas.sinUri ? {{}} : {{ uri: "file:///unidad-inventada/" + a.id }}), driveId: "unidad-inventada", id: a.id, name: a.nombre || partes[partes.length - 1],
    webUrl: a.webUrl || ("https://ejemplo.test/personal/usuario_inventado_xyz/Documents/" + encodeURIComponent(window.__carpetas.raizDeVerdad) + "/" + partes.map(encodeURIComponent).join("/")),
    lastModifiedDateTime: a.modificado, content: "Contenido inventado de Persona Inventada", summary: "Resumen inventado", isPartialContent: true }}; }};
  const mcp = {{ async callTool(servidor, herramienta, entrada) {{
    if (servidor === "Microsoft 365" && herramienta === "read_resource" && String(entrada.uri || "").startsWith("file:///unidad-inventada/")) return listar(entrada);
    if (!(servidor === "Microsoft 365" && herramienta === "sharepoint_search" && entrada.folderName)) {{
      if (otro) return otro.callTool(servidor, herramienta, entrada);
      const e = new Error("no"); e.code = "server_not_connected"; throw e;
    }}
    const c = window.__carpetas;
    c.llamadas.push(JSON.parse(JSON.stringify(entrada)));
    if (c.pausa) {{ c.pausa = false; await new Promise((r) => setTimeout(r, 400)); }}   // Una pausa corta, para ver la barra a mitad
    const pagina = Math.floor((entrada.offset || 0) / entrada.limit);
    if (c.fallarPagina === pagina || c.fallarLlamada === c.llamadas.length - 1) {{ const e = new Error("fallo"); e.code = c.codigoFallo || "upstream_error"; throw e; }}
    let lista = c.archivos.filter((a) => !entrada.afterDateTime || Date.parse(a.modificado) > Date.parse(entrada.afterDateTime));
    if (!entrada.afterDateTime && c.ocultosSinFecha) lista = lista.filter((a) => !c.ocultosSinFecha.includes(a.id));
    if (entrada.afterDateTime && c.reducidoConHora && !/T00:00:00(\\.000)?Z$/.test(entrada.afterDateTime)) lista = lista.filter((a) => !c.reducidoConHora.includes(a.id));
    if (c.crudo) {{
      const desde = entrada.offset || 0, ventana = c.ventana || entrada.limit;
      const trozo = c.crudo.slice(desde, desde + ventana).filter((i) => i >= 0).map((i) => lista[i]);
      const hayMas = desde + ventana < c.crudo.length;
      const resumen = {{ moreResults: hayMas, ...(hayMas ? {{ nextOffset: c.atascar ? desde : desde + ventana }} : {{}}) }};
      const total = c.totales && c.totales.length ? c.totales.shift() : lista.length + c.totalDeMas;
      if (hayMas || !c.sinTotalAlFinal) resumen.totalResultCount = total;
      const texto = [...trozo.map(objeto), resumen].map((o) => JSON.stringify(o)).join("\\n");
      return {{ content: [{{ type: "text", text: texto }}], payload: texto }};
    }}
    if (c.repetir) lista = [...lista.slice(0, c.repetir.posicion), lista[c.repetir.de], ...lista.slice(c.repetir.posicion)];
    const totalDeVerdad = lista.length + c.totalDeMas;
    if (c.ocultosAlIndice) lista = lista.filter((a) => !c.ocultosAlIndice.includes(a.id));
    if (c.perderAlAzar) lista = lista.filter((a) => azar(`${{c.semilla || 1}}|${{c.llamadas.length}}|${{a.id}}`) >= c.perderAlAzar);
    const trozo = lista.slice(entrada.offset || 0, (entrada.offset || 0) + entrada.limit);
    const hayMas = (entrada.offset || 0) + entrada.limit < lista.length;
    const texto = [...trozo.map(objeto), {{ moreResults: hayMas, ...(hayMas ? {{ nextOffset: (entrada.offset || 0) + entrada.limit }} : {{}}), totalResultCount: totalDeVerdad }}]
      .map((o) => JSON.stringify(o)).join("\\n");
    return {{ content: [{{ type: "text", text: texto }}], payload: texto }};
  }} }};
  window.claude.use = async (n) => {{
    if (n !== "mcp") return antes(n);
    if (window.__sinMcp) return null;
    otro = await antes(n);
    return mcp;
  }};
}})();
'''


# I-22: «eliminado» pide que el archivo falte en revisiones completas de dos días distintos. Las pruebas de antes
# hacen las dos revisiones con minutos de diferencia (y sus horas importan para otros pasos): esto pasa el faltaDesde
# de la foto al día anterior, como si la primera revisión en que faltó hubiera sido ayer.
JS_FALTA_DESDE_AYER = '''store.list("snapshotCarpetas").then(async (documentos) => {
  for (const documento of documentos) {
    const conFalta = Object.values(documento.archivos || {}).filter((a) => a.faltaDesde);
    conFalta.forEach((a) => { a.faltaDesde = new Date(Date.parse(a.faltaDesde) - 24 * 60 * 60 * 1000).toISOString(); });
    if (conFalta.length) await store.set("snapshotCarpetas", documento.id, documento);
  }
  return true;
})'''


def inventario_inventado(cuantos):
    """Devuelve cuantos archivos repartidos en tres asignaturas inventadas, con subcarpetas."""
    asignaturas = ['Asignatura Uno', 'Asignatura Dos', 'Asignatura Tres']
    return [archivo_inventado(n, f'{asignaturas[n % 3]}/Bloque {n % 4 + 1}/Unidad {n % 2 + 1}/Apuntes {n:03d}.pdf') for n in range(cuantos)]


async def probar_lector_carpetas(nav, url=URL_PANEL, fecha_simulada=None):
    # Funciones puras: la ruta relativa sale del webUrl sin el servidor ni el usuario
    ruta = lambda web, carpeta=CARPETA_AULA_INVENTADA: evaluar_o_nada(nav, f'rutaRelativaDeCarpeta({json.dumps(web)}, {json.dumps(carpeta)})')
    base_url = 'https://ejemplo.test/personal/usuario_inventado_xyz/Documents/'
    casos = [
        (base_url + 'Aula%20Inventada%202030/Asignatura%20Uno/Pr%C3%A1cticas/Enunciado.pdf', 'Asignatura Uno/Prácticas/Enunciado.pdf'),
        (base_url + 'aula%20inventada%202030/Asignatura%20Uno/Tema.pdf?web=1#arriba', 'Asignatura Uno/Tema.pdf'),
        (base_url + 'Aula%20Inventada%202030/Suelto.txt', 'Suelto.txt'),
        (base_url + 'Otra%20carpeta/Asignatura%20Uno/Tema.pdf', None),
        (base_url + 'Aula%20Inventada%202030', None)]
    obtenidas = [await ruta(web) for web, _ in casos]
    comprobar('Carpetas (lector): la ruta relativa sale del webUrl tras la carpeta del aula (sin servidor, usuario ni «?…»), y sin la carpeta se ignora',
              obtenidas == [esperada for _, esperada in casos], json.dumps(obtenidas, ensure_ascii=False))

    base = await leer_base_simulada(nav)
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [base, js_conector_carpetas(inventario_inventado(120))]
        A, conexion, contexto = await abrir_pestana_canvas(navegador_cdp, url, guiones)
        try:
            ev = lambda expresion: evaluar_o_nada(A, expresion)
            # Sin el nombre de la carpeta: no se lee nada
            estado = await ev('fuentes.estado().then(e => e.carpetas || null)') or {}
            r = await ev('fuentes.leerCarpetas({})') or {}
            comprobar('Carpetas (lector): sin el nombre de la carpeta no está disponible, no llama al conector y lo explica',
                      estado.get('disponible') is False and r.get('ok') is False and r.get('motivo') == 'Escribe el nombre de la carpeta del aula en Ajustes.'
                      and await ev('window.__carpetas.llamadas.length') == 0, f'{estado} {r}')
            await ev(f'guardarAjuste({{ carpetaAula: {json.dumps(CARPETA_AULA_INVENTADA)} }})')
            comprobar('Carpetas (lector): con el nombre puesto está disponible (no depende del Excel)',
                      (await ev('fuentes.estado().then(e => e.carpetas)') or {}).get('disponible') is True
                      and (await ev('fuentes.estado().then(e => e.excel)') or {}).get('disponible') is False)

            # Lectura completa de 120 archivos: tres páginas de 50
            r = await ev('fuentes.leerCarpetas({})') or {}
            llamadas = await ev('window.__carpetas.llamadas') or []
            comprobar('Carpetas (lector): la lectura completa pagina de 50 en 50 hasta el final (3 páginas, 120 archivos)',
                      r.get('ok') is True and r.get('completa') is True and len(r.get('archivos') or []) == 120
                      and [l.get('offset') for l in llamadas] == [0, 50, 100], f'{r.get("ok")} {len(r.get("archivos") or [])} {[l.get("offset") for l in llamadas]}')
            comprobar('Carpetas (lector): busca con query «*», folderName = la carpeta, limit 50 y sin afterDateTime',
                      bool(llamadas) and all(l.get('query') == '*' and l.get('folderName') == CARPETA_AULA_INVENTADA and l.get('limit') == 50
                                             and 'afterDateTime' not in l for l in llamadas), json.dumps(llamadas[:1], ensure_ascii=False))
            primero = (r.get('archivos') or [{}])[0]
            texto_r = json.dumps(r, ensure_ascii=False)
            comprobar('Carpetas (lector): de cada archivo solo se queda id, nombre, ruta relativa y fecha (ni webUrl, ni usuario, ni contenido)',
                      sorted(primero) == ['id', 'modificado', 'nombre', 'ruta'] and primero.get('ruta', '').startswith('Asignatura')
                      and 'usuario_inventado' not in texto_r and 'ejemplo.test' not in texto_r and 'Persona Inventada' not in texto_r
                      and 'Resumen inventado' not in texto_r, json.dumps(primero, ensure_ascii=False))

            # Lectura desde una fecha: afterDateTime
            await ev('window.__carpetas.llamadas = []; window.__carpetas.archivos[3].modificado = "2026-11-04T09:00:00Z"; window.__carpetas.archivos[7].modificado = "2026-11-04T09:30:00Z"')
            r = await ev('fuentes.leerCarpetas({ desde: "2026-11-03T00:00:00.000Z" })') or {}
            llamadas = await ev('window.__carpetas.llamadas') or []
            comprobar('Carpetas (lector): con «desde» pide afterDateTime y trae solo lo cambiado después',
                      r.get('ok') is True and r.get('completa') is False and len(r.get('archivos') or []) == 2
                      and [l.get('afterDateTime') for l in llamadas] == ['2026-11-03T00:00:00Z'], f'{r} {llamadas}')

            # Si falla una página a mitad, no vale nada
            await ev('window.__carpetas.fallarPagina = 1; window.__carpetas.llamadas = []')
            r = await ev('fuentes.leerCarpetas({})') or {}
            comprobar('Carpetas (lector): si falla una página a mitad, ok false, sin archivos y con el motivo',
                      r.get('ok') is False and r.get('archivos') == [] and 'Microsoft 365' in (r.get('motivo') or ''), str(r)[:200])
            # El total solo orienta (I-11): si se aleja poco de lo leído, la lectura vale sin aviso
            await ev('window.__carpetas.fallarPagina = null; window.__carpetas.totalDeMas = 3')
            r = await ev('fuentes.leerCarpetas({})') or {}
            # Desde I-19: si el total es mayor que lo leído, aunque sea por poco, la lectura vale pero avisa (y la revisión
            # no da nada por eliminado)
            comprobar('Carpetas (lector): si totalResultCount es mayor por poco (123 y llegan 120), la lectura vale pero avisa',
                      r.get('ok') is True and len(r.get('archivos') or []) == 120 and r.get('entradas') == 120 and r.get('total') == 123
                      and r.get('faltanArchivos') is True and (r.get('aviso') or '').startswith('Llegaron 120 archivos y la búsqueda decía 123;'),
                      str({k: r.get(k) for k in ('ok', 'entradas', 'total', 'aviso', 'motivo')}))
            # Un id repetido por el índice no es un fallo: cuenta una vez
            await ev('window.__carpetas.totalDeMas = 0; window.__carpetas.repetir = { posicion: 60, de: 10 }')
            r = await ev('fuentes.leerCarpetas({})') or {}
            ids = [a['id'] for a in r.get('archivos') or []]
            comprobar('Carpetas (lector): si el índice repite un id, la lectura vale y el archivo cuenta una vez',
                      r.get('ok') is True and len(ids) == 120 and len(set(ids)) == 120, f'{r.get("ok")} {len(ids)} {len(set(ids))}')
            # I-11: páginas como las reales (offset en bruto, páginas cortas o vacías, total que cambia). 13 archivos en 32
            # posiciones: con ventana 8, la primera página trae 7, la segunda 5, la tercera ninguna (y dice que hay más) y la cuarta 1
            hueco = -1
            crudo = [0, 1, 2, 3, 4, 5, 6, hueco, 7, 8, hueco, 9, 10, hueco, 11, hueco] + [hueco] * 8 + [12] + [hueco] * 7
            preparar = lambda extra='': ev(f'window.__carpetas.repetir = null; window.__carpetas.totalDeMas = 0; window.__carpetas.archivos = {json.dumps(inventario_inventado(13))}; '
                                           f'window.__carpetas.crudo = {json.dumps(crudo)}; window.__carpetas.ventana = 8; window.__carpetas.llamadas = []; {extra} 0')
            resumir = lambda r: str({k: r.get(k) for k in ('ok', 'entradas', 'total', 'aviso', 'motivo')}) + f' {len(r.get("archivos") or [])}'
            await preparar()
            r = await ev('fuentes.leerCarpetas({})') or {}
            llamadas = await ev('window.__carpetas.llamadas') or []
            comprobar('Carpetas (lector, I-11): páginas cortas (7, 5, 0 y 1 archivos) avanzando con nextOffset en bruto: lectura buena con los 13',
                      r.get('ok') is True and len(r.get('archivos') or []) == 13 and [l.get('offset') for l in llamadas] == [0, 8, 16, 24]
                      and all(l.get('limit') == 50 for l in llamadas), resumir(r) + f' {[l.get("offset") for l in llamadas]}')
            # Muchas páginas cortas: 45 páginas de 1 archivo (más que el máximo anterior de 40)
            await ev(f'window.__carpetas.archivos = {json.dumps(inventario_inventado(45))}; window.__carpetas.crudo = {json.dumps(list(range(45)))}; window.__carpetas.ventana = 1; window.__carpetas.llamadas = []; 0')
            r = await ev('fuentes.leerCarpetas({})') or {}
            comprobar('Carpetas (lector, I-11): 45 páginas de un archivo se leen enteras (el máximo de páginas es 60)',
                      r.get('ok') is True and len(r.get('archivos') or []) == 45 and await ev('window.__carpetas.llamadas.length') == 45, resumir(r))
            # El total baja mientras se pagina (15, 14, 13) y la última página ya no lo trae
            await preparar('window.__carpetas.totales = [15, 14, 13]; window.__carpetas.sinTotalAlFinal = true;')
            r = await ev('fuentes.leerCarpetas({})') or {}
            comprobar('Carpetas (lector, I-11): el total baja mientras se pagina (15, 14, 13) y la última página no lo trae: la lectura vale, sin aviso',
                      r.get('ok') is True and len(r.get('archivos') or []) == 13 and r.get('total') == 13 and r.get('aviso') is None, resumir(r))
            await preparar('window.__carpetas.sinTotalAlFinal = false; window.__carpetas.totales = [15, 14, 12, 12];')
            r = await ev('fuentes.leerCarpetas({})') or {}
            comprobar('Carpetas (lector, I-11): el último total (12) no cuadra con los 13 leídos por menos de un 10 %: vale y sin aviso',
                      r.get('ok') is True and len(r.get('archivos') or []) == 13 and r.get('total') == 12 and r.get('aviso') is None, resumir(r))
            await preparar('window.__carpetas.totales = [20, 20, 20, 20];')
            r = await ev('fuentes.leerCarpetas({})') or {}
            comprobar('Carpetas (lector, I-11): si el total se aleja más de un 10 % (20 y llegan 13), vale igual pero con aviso con los dos números',
                      r.get('ok') is True and len(r.get('archivos') or []) == 13
                      and r.get('aviso') == 'Llegaron 13 archivos y la búsqueda decía 20; puede faltar alguno (solo se da por eliminado lo que falta otro día y no está en su carpeta).', resumir(r))
            # Falla una página después de la vacía: no vale nada, con el motivo del conector
            await preparar('window.__carpetas.totales = null; window.__carpetas.fallarLlamada = 3;')
            r = await ev('fuentes.leerCarpetas({})') or {}
            comprobar('Carpetas (lector, I-11): si falla una página (la cuarta, tras una vacía), ok false, sin archivos y con el motivo del conector',
                      r.get('ok') is False and r.get('archivos') == [] and 'Microsoft 365' in (r.get('motivo') or '')
                      and await ev('window.__carpetas.llamadas.length') == 4, resumir(r))
            # Un id repetido entre la primera y la segunda página cuenta una vez (y el total, de 13, cuadra)
            crudo_repetido = [0, 1, 2, 3, 4, 5, 6, hueco, 3, 7, 8, 9, 10, 11, 12, hueco]
            await preparar(f'window.__carpetas.fallarLlamada = null; window.__carpetas.crudo = {json.dumps(crudo_repetido)};')
            r = await ev('fuentes.leerCarpetas({})') or {}
            ids = [a['id'] for a in r.get('archivos') or []]
            comprobar('Carpetas (lector, I-11): un id repetido entre páginas cuenta una vez (13 archivos, 13 entradas, sin aviso)',
                      r.get('ok') is True and len(ids) == 13 and len(set(ids)) == 13 and r.get('entradas') == 13 and r.get('aviso') is None, resumir(r))
            # Un nextOffset que no avanza: no se puede seguir (y no se queda dando vueltas)
            await preparar('window.__carpetas.atascar = true;')
            r = await ev('fuentes.leerCarpetas({})') or {}
            comprobar('Carpetas (lector, I-11): si nextOffset no avanza, ok false («no ha llegado entera») tras una sola página',
                      r.get('ok') is False and 'entera' in (r.get('motivo') or '') and await ev('window.__carpetas.llamadas.length') == 1, resumir(r))
            await ev('window.__carpetas.atascar = false; window.__carpetas.crudo = null; window.__carpetas.ventana = null; 0')

            # Dos archivos distintos con el mismo nombre en dos carpetas: dos entradas; uno fuera de la carpeta, se ignora
            await ev('''window.__carpetas.repetir = null; window.__carpetas.archivos = [
                { id: "ID-MISMO-NOMBRE-1", ruta: "Asignatura Uno/Tema 1/Enunciado.pdf", modificado: "2026-11-01T10:00:00Z" },
                { id: "ID-MISMO-NOMBRE-2", ruta: "Asignatura Dos/Tema 1/Enunciado.pdf", modificado: "2026-11-01T10:00:00Z" },
                { id: "ID-FUERA", ruta: "x.pdf", modificado: "2026-11-01T10:00:00Z", webUrl: "https://ejemplo.test/personal/usuario_inventado_xyz/Documents/Otra/x.pdf" }]''')
            r = await ev('fuentes.leerCarpetas({})') or {}
            comprobar('Carpetas (lector): dos archivos distintos con el mismo nombre en dos carpetas son dos entradas; uno fuera de la carpeta se ignora (y la lectura vale)',
                      r.get('ok') is True and sorted(a['ruta'] for a in r.get('archivos') or []) == ['Asignatura Dos/Tema 1/Enunciado.pdf', 'Asignatura Uno/Tema 1/Enunciado.pdf'],
                      json.dumps(r, ensure_ascii=False)[:300])
            # Dos archivos sin la carpeta en su dirección: se ignoran, se cuentan en sinRuta y el total sigue cuadrando
            await ev('''window.__carpetas.archivos = [
                ...Array.from({ length: 55 }, (_, n) => ({ id: "ID-CON-RUTA-" + n, ruta: "Asignatura Uno/Tema/Apuntes " + n + ".pdf", modificado: "2026-11-01T10:00:00Z" })),
                { id: "ID-SIN-RUTA-1", ruta: "a.pdf", modificado: "2026-11-01T10:00:00Z", webUrl: "https://ejemplo.test/_layouts/15/Doc.aspx?sourcedoc=%7Binventado%7D&file=a.docx" },
                { id: "ID-SIN-RUTA-2", ruta: "b.pdf", modificado: "2026-11-01T10:00:00Z", webUrl: "https://ejemplo.test/_layouts/15/Doc.aspx?sourcedoc=%7Botro%7D&file=b.docx" }]''')
            r = await ev('fuentes.leerCarpetas({})') or {}
            comprobar('Carpetas (lector): 2 archivos sin la carpeta en su dirección → sinRuta 2, el resto bien y el total cuadra (las ignoradas cuentan)',
                      r.get('ok') is True and r.get('sinRuta') == 2 and len(r.get('archivos') or []) == 55
                      and 'Doc.aspx' not in json.dumps(r) and 'sourcedoc' not in json.dumps(r), f'{r.get("ok")} {r.get("sinRuta")} {len(r.get("archivos") or [])}')
            # Errores del conector, según su código
            await ev('window.__carpetas.fallarPagina = 0; window.__carpetas.codigoFallo = "needs_reauth"')
            r = await ev('fuentes.leerCarpetas({})') or {}
            comprobar('Carpetas (lector): un fallo del conector se explica según su código («volver a conectar Microsoft 365»)',
                      r.get('ok') is False and 'volver a conectar Microsoft 365' in (r.get('motivo') or ''), str(r))
            await ev('window.__carpetas.fallarPagina = null; window.__carpetas.codigoFallo = null')
            consola = '|'.join(A.consola)
            comprobar('Carpetas (lector): la consola no escribe rutas, usuarios ni contenido', 'usuario_inventado' not in consola and 'Asignatura Uno' not in consola and 'Persona Inventada' not in consola)
            errores = [e for e in errores_canvas(A) if 'No se han podido leer las carpetas' not in str(e)]
            comprobar('Carpetas (lector): sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await conexion.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)
    # Sin claude.ai (este navegador): las carpetas no se leen a mano
    r = await evaluar_o_nada(nav, 'fuentes.leerCarpetas({})') or {}
    comprobar('Carpetas (lector): fuera de claude.ai no se leen (no hay lectura a mano)', r.get('ok') is False and r.get('archivos') == [], str(r))

async def probar_novedades_carpetas(nav, url=URL_PANEL):
    """Etapa 6d, parte 2: comparar con la foto (nuevo, modificado, renombrado, movido, eliminado), margen, revisión
    completa diaria y manual, fallo sin cambios, y dos dispositivos. Momentos fijos inventados (se pasan a revisarCarpetas)."""
    T1, T2, T3, T4 = '2026-11-03T08:00:00.000Z', '2026-11-03T12:00:00.000Z', '2026-11-03T16:00:00.000Z', '2026-11-03T20:00:00.000Z'
    MANANA = '2026-11-04T09:00:00.000Z'
    inventario = inventario_inventado(300)
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = [JS_BASE_DOS_DISPOSITIVOS, js_conector_carpetas(inventario)]
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, guiones)
        conexion_b = None
        try:
            ev = lambda expresion: evaluar_o_nada(A, expresion)
            novedades = lambda pestana=A: evaluar_o_nada(pestana, 'store.list("novedadesCarpetas").then(l => l.sort((a, b) => a.id.localeCompare(b.id)))')
            await ev(f'window.__latenciaMs = 1; window.__retrasoEventosMs = 5; guardarAjuste({{ carpetaAula: {json.dumps(CARPETA_AULA_INVENTADA)} }})')
            await A.esperar(300)

            # 1) Primera vez: solo la foto, ninguna novedad
            r = await ev(f'revisarCarpetas({{ ahora: "{T1}" }})') or {}
            foto = await ev('store.list("snapshotCarpetas")') or []
            tamanos = [len(json.dumps(d, ensure_ascii=False).encode()) for d in foto]
            comprobar('Carpetas: la primera vez solo hace la foto (completa) y no marca nada como nuevo',
                      r.get('ok') and r.get('primeraVez') and r.get('completa') and await novedades() == [], str(r))
            comprobar('Carpetas: la foto es un documento por asignatura (3), con los 300 archivos y lejos de los 256 KiB por documento',
                      sorted(d['id'] for d in foto) == ['Asignatura Dos', 'Asignatura Tres', 'Asignatura Uno']
                      and sum(len(d['archivos']) for d in foto) == 300 and max(tamanos or [10**9]) < 256 * 1024 / 4, str(tamanos))
            ajustes = await ev('leerAjustes()') or {}
            comprobar('Carpetas: apunta la última revisión y la última revisión completa (y quita el aviso)',
                      ajustes.get('carpetasRevisadasEl') == T1 and ajustes.get('carpetasRevisionCompletaEl') == T1 and not ajustes.get('avisoCarpetas'))

            # 2) Nuevo y modificado, leyendo solo lo cambiado desde la última vez menos 2 h
            await ev('''window.__carpetas.llamadas = [];
                window.__carpetas.archivos.push({ id: "ID-NUEVO-1", ruta: "Asignatura Uno/Bloque 1/Unidad 1/Nuevo inventado.pdf", modificado: "2026-11-03T10:00:00Z" });
                window.__carpetas.archivos[5].modificado = "2026-11-03T11:00:00Z"; 0''')
            r = await ev(f'revisarCarpetas({{ ahora: "{T2}" }})') or {}
            llamadas = await ev('window.__carpetas.llamadas') or []
            tipos = sorted((n['tipo'], n['idArchivo']) for n in await novedades() or [])
            # Desde el 11 nov, afterDateTime va a medianoche UTC del día de «última revisión menos 2 h» (06:00 → 00:00)
            comprobar('Carpetas: cada vez lee solo lo cambiado desde la última revisión menos 2 h (afterDateTime, a medianoche UTC de ese día)',
                      r.get('ok') and not r.get('completa') and [l.get('afterDateTime') for l in llamadas] == ['2026-11-03T00:00:00Z'], json.dumps(llamadas[:1]))
            comprobar('Carpetas: un archivo que no estaba es «nuevo» y uno que estaba con otra fecha es «modificado»',
                      tipos == [('modificado', 'ID-ARCHIVO-0005'), ('nuevo', 'ID-NUEVO-1')], str(tipos))

            # 3) El margen: lo que vuelve a salir con la misma fecha no es novedad; lo que llegó tarde al índice, sí
            await ev('window.__carpetas.archivos[8].modificado = "2026-11-03T11:30:00Z"; 0')   # Antes de T2, pero el índice no lo tenía en T2
            r = await ev(f'revisarCarpetas({{ ahora: "{T3}" }})') or {}
            tipos = sorted((n['tipo'], n['idArchivo']) for n in await novedades() or [])
            comprobar('Carpetas: con el margen de 2 h se ve lo que el índice tardó en tener, y lo ya visto con la misma fecha no se repite',
                      tipos == [('modificado', 'ID-ARCHIVO-0005'), ('modificado', 'ID-ARCHIVO-0008'), ('nuevo', 'ID-NUEVO-1')], str(tipos))

            # 4) Varias modificaciones del mismo archivo: un documento por fecha, la tarjeta enseña la más reciente
            await ev('window.__carpetas.archivos[5].modificado = "2026-11-03T18:00:00Z"; 0')
            await ev(f'revisarCarpetas({{ ahora: "{T4}" }})')
            del_cinco = [n for n in await novedades() or [] if n['idArchivo'] == 'ID-ARCHIVO-0005']
            ensenadas = [n for n in await ev('store.list("novedadesCarpetas").then(novedadesCarpetasParaEnsenar)') or [] if n['idArchivo'] == 'ID-ARCHIVO-0005']
            comprobar('Carpetas: varias modificaciones entre lecturas son un documento por fecha, pero se enseña solo la más reciente sin ver',
                      len(del_cinco) == 2 and len(ensenadas) == 1 and ensenadas[0]['modificado'] == '2026-11-03T18:00:00Z', json.dumps(ensenadas))

            # 5) Renombrado y movido (mismo id), y archivos movidos a otra asignatura cambian de documento en la foto
            await ev('''window.__carpetas.archivos[10].ruta = window.__carpetas.archivos[10].ruta.replace("Apuntes 010", "Apuntes diez renombrado");
                window.__carpetas.archivos[10].modificado = "2026-11-03T21:00:00Z";
                window.__carpetas.archivos[11].ruta = "Asignatura Uno/Otra carpeta/Apuntes 011.pdf"; window.__carpetas.archivos[11].modificado = "2026-11-03T21:00:00Z"; 0''')
            await ev('revisarCarpetas({ ahora: "2026-11-03T22:00:00.000Z" })')
            por_archivo = {n['idArchivo']: n for n in await novedades() or [] if n['tipo'] in ('renombrado', 'movido')}
            diez, once = por_archivo.get('ID-ARCHIVO-0010', {}), por_archivo.get('ID-ARCHIVO-0011', {})
            foto = {d['id']: d for d in await ev('store.list("snapshotCarpetas")') or []}
            comprobar('Carpetas: mismo id con otro nombre en la misma carpeta = «renombrado» (con el nombre anterior)',
                      diez.get('tipo') == 'renombrado' and diez.get('nombreAnterior') == 'Apuntes 010.pdf' and diez.get('nombre') == 'Apuntes diez renombrado.pdf', json.dumps(diez, ensure_ascii=False))
            comprobar('Carpetas: mismo id en otra carpeta = «movido» (con la ruta anterior), y en la foto pasa a su asignatura nueva',
                      once.get('tipo') == 'movido' and once.get('rutaAnterior', '').startswith('Asignatura Tres/') and once.get('ruta') == 'Asignatura Uno/Otra carpeta/Apuntes 011.pdf'
                      and 'ID-ARCHIVO-0011' in foto.get('Asignatura Uno', {}).get('archivos', {}) and 'ID-ARCHIVO-0011' not in foto.get('Asignatura Tres', {}).get('archivos', {}),
                      json.dumps(once, ensure_ascii=False))

            # 6) Eliminado: la lectura de cada vez no lo ve; la revisión completa (botón) sí
            await ev('window.__carpetas.archivos = window.__carpetas.archivos.filter(a => a.id !== "ID-ARCHIVO-0020"); 0')
            await ev('revisarCarpetas({ ahora: "2026-11-03T22:30:00.000Z" })')
            sin_eliminado = not [n for n in await novedades() or [] if n['tipo'] == 'eliminado']
            await ev('window.__carpetas.llamadas = []')
            r = await ev('revisarCarpetas({ completa: true, ahora: "2026-11-03T22:45:00.000Z" })') or {}
            llamadas = await ev('window.__carpetas.llamadas') or []
            # Desde el 11 nov, la primera revisión completa en que falta no lo da por eliminado (faltaDesde); la segunda, sí
            sin_eliminado = sin_eliminado and not [n for n in await novedades() or [] if n['tipo'] == 'eliminado'] and r.get('sinLlegar') == 1
            await ev(JS_FALTA_DESDE_AYER)   # I-22: la primera falta tiene que ser de otro día
            await ev('revisarCarpetas({ completa: true, ahora: "2026-11-03T22:46:00.000Z" })')
            eliminados = [n for n in await novedades() or [] if n['tipo'] == 'eliminado']
            # Desde I-19, después de las 6 páginas sin fecha va la pasada de recientes (afterDateTime de hace 14 días)
            sin_fecha = [l for l in llamadas if 'afterDateTime' not in l]
            comprobar('Carpetas: lo eliminado solo se ve en revisiones completas, y si falta en dos seguidas (la de cada vez no lo ve); «Revisión completa» lee todo',
                      sin_eliminado and r.get('completa') and [n['idArchivo'] for n in eliminados] == ['ID-ARCHIVO-0020']
                      and len(sin_fecha) == 6 and llamadas[:6] == sin_fecha
                      and {l.get('afterDateTime') for l in llamadas[6:]} == {'2026-10-19T00:00:00Z'}, f'{sin_eliminado} {r} {len(llamadas)}')
            foto_texto = json.dumps(await ev('store.list("snapshotCarpetas")'))
            comprobar('Carpetas: lo eliminado sale de la foto (y lo demás sigue en ella)', 'ID-ARCHIVO-0020' not in foto_texto and 'ID-ARCHIVO-0021' in foto_texto)

            # 6b) I-11: si una revisión completa trae menos del 90 % de la foto, no cambia nada y lo dice
            estado_carpetas = 'Promise.all([store.list("snapshotCarpetas"), store.list("novedadesCarpetas"), leerAjustes().then(a => [a.carpetasRevisadasEl, a.carpetasRevisionCompletaEl])])'
            antes = await ev(estado_carpetas)
            await ev('window.__carpetasGuardadas = window.__carpetas.archivos; window.__carpetas.archivos = window.__carpetas.archivos.slice(40); 0')
            r = await ev('revisarCarpetas({ completa: true, ahora: "2026-11-03T22:50:00.000Z" })') or {}
            despues = await ev(estado_carpetas)
            comprobar('Carpetas (I-11): una revisión completa con menos del 90 % de la foto (faltan 40 de 300) no marca eliminados ni cambia la foto, y avisa',
                      r.get('ok') is False and r.get('motivo') == 'La lista llegó incompleta; no se ha cambiado nada.' and antes is not None and antes == despues
                      and await ev('leerAjustes().then(a => a.avisoCarpetas)') == 'La lista llegó incompleta; no se ha cambiado nada.', str(r))
            await ev('window.__carpetas.archivos = window.__carpetasGuardadas.slice(10); 0')
            r = await ev('revisarCarpetas({ completa: true, ahora: "2026-11-03T22:55:00.000Z" })') or {}
            primera = r.get('ok') is True and r.get('sinLlegar') == 10 and not r.get('cuantas', {}).get('eliminado')
            await ev(JS_FALTA_DESDE_AYER)   # I-22: la primera falta tiene que ser de otro día
            r = await ev('revisarCarpetas({ completa: true, ahora: "2026-11-03T22:57:00.000Z" })') or {}   # Segunda seguida
            eliminados = [n for n in await novedades() or [] if n['tipo'] == 'eliminado']
            comprobar('Carpetas (I-11): con más del 90 % (faltan 10 de 300), la revisión completa vale; esos 10 salen eliminados en la segunda seguida',
                      primera and r.get('ok') is True and r.get('cuantas', {}).get('eliminado') == 10 and len(eliminados) == 11
                      and not await ev('leerAjustes().then(a => a.avisoCarpetas)'), str(r))

            # 7) Revisión completa diaria: la primera lectura de cada día (hora de Madrid) lee todo
            dias = await ev('[diaEnMadrid("2026-11-03T22:45:00.000Z"), diaEnMadrid("2026-11-03T23:30:00.000Z"), diaEnMadrid("2026-07-03T22:30:00.000Z")]')
            comprobar('Carpetas: el día se cuenta en la hora de Madrid (23:30 UTC de noviembre ya es el día siguiente; en verano, 22:30 UTC también)',
                      dias == ['2026-11-03', '2026-11-04', '2026-07-04'], str(dias))
            await ev('window.__carpetas.llamadas = []')
            r = await ev(f'revisarCarpetas({{ ahora: "{MANANA}" }})') or {}
            llamadas = await ev('window.__carpetas.llamadas') or []
            hace_14 = '2026-10-20T00:00:00Z'   # MANANA menos 15 días, a medianoche UTC
            comprobar('Carpetas: la primera revisión de cada día (hora de Madrid) es completa sin pulsar nada',
                      r.get('completa') is True and bool(llamadas) and 'afterDateTime' not in llamadas[0]
                      and {l['afterDateTime'] for l in llamadas if 'afterDateTime' in l} == {hace_14}, f'{r} {hace_14} {[l.get("afterDateTime") for l in llamadas]}')
            r = await ev('revisarCarpetas({ ahora: "2026-11-04T10:00:00.000Z" })') or {}
            comprobar('Carpetas: y la segunda de ese día ya no', r.get('completa') is False, str(r))

            # 8) Si falla a mitad, no cambia nada (ni la foto, ni las fechas, ni las novedades)
            antes = await ev('Promise.all([store.list("snapshotCarpetas"), store.list("novedadesCarpetas"), leerAjustes().then(a => [a.carpetasRevisadasEl, a.carpetasRevisionCompletaEl])])')
            await ev('window.__carpetas.fallarPagina = 2; window.__carpetas.archivos.push({ id: "ID-NO-DEBE-SALIR", ruta: "Asignatura Uno/x.pdf", modificado: "2026-11-04T10:30:00Z" }); 0')
            r = await ev('revisarCarpetas({ completa: true, ahora: "2026-11-04T11:00:00.000Z" })') or {}
            despues = await ev('Promise.all([store.list("snapshotCarpetas"), store.list("novedadesCarpetas"), leerAjustes().then(a => [a.carpetasRevisadasEl, a.carpetasRevisionCompletaEl])])')
            comprobar('Carpetas: si falla una página a mitad, «no se pudo» y no cambia nada (ni foto, ni novedades, ni fechas); el motivo queda en el aviso',
                      r.get('ok') is False and antes is not None and antes == despues and bool(await ev('leerAjustes().then(a => a.avisoCarpetas)')), str(r))
            await ev('window.__carpetas.fallarPagina = null; window.__carpetas.archivos = window.__carpetas.archivos.filter(a => a.id !== "ID-NO-DEBE-SALIR"); 0')

            # 9) Dos dispositivos: B marca como visto y A lo ve; una lectura que llega tarde no lo deshace; dos lecturas a la vez no duplican
            pestana_b, conexion_b = await abrir_otra_pestana(navegador_cdp, contexto, url + '#hoy', guiones)
            await esperar_panel_listo(pestana_b, url)
            await evaluar_o_nada(pestana_b, 'window.__latenciaMs = 1; window.__retrasoEventosMs = 5; 0')
            sin_ver = len([n for n in await novedades() or [] if not n.get('visto')])
            marcadas = await evaluar_o_nada(pestana_b, 'marcarNovedadesCarpetasVistas("2026-11-04T12:00:00.000Z")')
            await A.esperar(600)
            en_a = await novedades() or []
            comprobar('Carpetas: si un dispositivo marca como visto, el otro lo ve (y la foto no se toca)',
                      marcadas == sin_ver and sin_ver > 0 and en_a and all(n.get('visto') for n in en_a), f'{marcadas} {sin_ver}')
            await ev('store.list("novedadesCarpetas").then(l => guardarNovedadesCarpetas(l.map(({ visto, vistaEl, ...resto }) => resto)))')
            await A.esperar(400)
            comprobar('Carpetas: una lectura que llega tarde (vuelve a escribir las mismas novedades) no deshace el «visto»',
                      all(n.get('visto') for n in await novedades(pestana_b) or [{}]))
            await ev('window.__carpetas.archivos.push({ id: "ID-A-LA-VEZ", ruta: "Asignatura Dos/A la vez.pdf", modificado: "2026-11-04T12:30:00Z" }); 0')
            await evaluar_o_nada(pestana_b, 'window.__carpetas.archivos.push({ id: "ID-A-LA-VEZ", ruta: "Asignatura Dos/A la vez.pdf", modificado: "2026-11-04T12:30:00Z" }); 0')
            await asyncio.gather(ev('revisarCarpetas({ ahora: "2026-11-04T13:00:00.000Z" })'),
                                 evaluar_o_nada(pestana_b, 'revisarCarpetas({ ahora: "2026-11-04T13:00:00.000Z" })'))
            await A.esperar(600)
            a_la_vez = [n for n in await novedades() or [] if n['idArchivo'] == 'ID-A-LA-VEZ']
            comprobar('Carpetas: dos lecturas a la vez en dos dispositivos no duplican la novedad (id determinista)', len(a_la_vez) == 1, json.dumps(a_la_vez))

            # 10) Copia de seguridad: la colección nueva va en la copia
            comprobar('Carpetas: las novedades y la foto van en la copia de seguridad',
                      await ev('leerTodasLasColecciones().then(c => "novedadesCarpetas" in c && "snapshotCarpetas" in c && c.novedadesCarpetas.length > 0)') is True)
            errores = [e for e in errores_canvas(A) if 'No se han podido leer las carpetas' not in str(e)]
            comprobar('Carpetas: sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await conexion_a.close()
            if conexion_b:
                await conexion_b.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)

async def probar_pendientes_carpetas(nav, url=URL_PANEL):
    """I-19, parte de datos: archivos por revisar (pendientesCarpetas), foto inicial sin foto o con foto vacía, revisión
    completa sin archivos, otra carpeta de nombre parecido, cambio de carpeta y retención. Todo inventado (carpetas,
    ids, nombres y fechas); los momentos se pasan a revisarCarpetas, así no depende del día en que se ejecuta."""
    T0 = '2026-11-09T10:00:00.000Z'                       # Foto inicial
    T1, T2, T3 = '2026-11-09T12:00:00.000Z', '2026-11-09T13:00:00.000Z', '2026-11-09T14:00:00.000Z'
    T4, T5, T6 = '2026-11-09T15:00:00.000Z', '2026-11-09T16:00:00.000Z', '2026-11-09T17:00:00.000Z'
    ANTIGUA = '2025-10-01T09:00:00Z'                       # Fecha del archivo de hace un año (el profesor lo sincroniza)
    inventario = inventario_inventado(30)                 # Todos con fecha 2026-11-01: más de 7 días antes de T0
    reciente = archivo_inventado(900, 'Asignatura Uno/Bloque 1/Reciente inventado.pdf', '2026-11-05T10:00:00Z')
    txt_de_hoy = archivo_inventado(901, 'Nota de hoy inventada.txt', '2026-11-09T07:30:00Z')   # En la raíz
    base_web = 'https://ejemplo.test/personal/usuario_inventado_xyz/Documents/'
    otra_carpeta = [archivo_inventado(950 + n, f'Lista inventada/Persona Inventada {n}.pdf') | {
        'webUrl': base_web + 'Compartida%20' + CARPETA_AULA_INVENTADA.replace(' ', '%20') + f'/Lista%20inventada/Persona%20Inventada%20{n}.pdf'}
        for n in range(2)]
    doc_aspx = archivo_inventado(960, 'x.docx') | {'webUrl': 'https://ejemplo.test/_layouts/15/Doc.aspx?sourcedoc=%7Binventado%7D&file=x.docx'}
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = [JS_BASE_DOS_DISPOSITIVOS, js_conector_carpetas([])]
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, guiones)
        conexion_b = None
        try:
            ev = lambda expresion, pestana=A: evaluar_o_nada(pestana, expresion)
            pendientes = lambda pestana=A: evaluar_o_nada(pestana, 'store.list("pendientesCarpetas").then(l => l.sort((a, b) => a.id.localeCompare(b.id)))')
            por_revisar = lambda pestana=A: evaluar_o_nada(pestana, 'store.list("pendientesCarpetas").then(l => pendientesCarpetasPorRevisar(l).map(d => d.idArchivo))')
            # Un campo con null cuenta como «no está» (store.update con null lo quita): se comparan sin ellos
            por_archivo = lambda lista: {d.get('idArchivo'): {k: v for k, v in d.items() if v is not None} for d in lista or []}
            poner_archivos = lambda lista: ev(f'window.__carpetas.archivos = {json.dumps(lista, ensure_ascii=False)}; window.__carpetas.llamadas = []; 0')
            estado = ('Promise.all([store.list("snapshotCarpetas"), store.list("novedadesCarpetas"), store.list("pendientesCarpetas"), '
                      'leerAjustes().then(a => [a.carpetasRevisadasEl, a.carpetasRevisionCompletaEl, a.carpetasFotoInicialEl])])')
            await ev(f'window.__latenciaMs = 1; window.__retrasoEventosMs = 5; guardarAjuste({{ carpetaAula: {json.dumps(CARPETA_AULA_INVENTADA)} }})')
            await A.esperar(300)

            # 1) Lector: otra carpeta cuyo nombre CONTIENE el de la del aula se descarta antes de guardar nada y no cuenta
            #    como «no se han podido situar»; una dirección sin carpeta (Doc.aspx) sí cuenta
            await poner_archivos(inventario[:3] + otra_carpeta + [doc_aspx])
            r = await ev('fuentes.leerCarpetas({})') or {}
            texto_r = json.dumps(r, ensure_ascii=False)
            comprobar('Carpetas (I-19): los archivos de otra carpeta de nombre parecido se descartan sin contarlos; solo el Doc.aspx cuenta como «sin situar»',
                      r.get('ok') is True and len(r.get('archivos') or []) == 3 and r.get('sinRuta') == 1
                      and 'Compartida' not in texto_r and 'Persona Inventada' not in texto_r and 'Lista inventada' not in texto_r,
                      f'{r.get("ok")} {len(r.get("archivos") or [])} sinRuta={r.get("sinRuta")}')

            # 2) Revisión completa sin ningún archivo (el nombre no casa): no vale, lo dice y no hace la foto
            await poner_archivos(otra_carpeta)
            antes = await ev(estado)
            r = await ev(f'revisarCarpetas({{ ahora: "{T0}" }})') or {}
            esperado = (f'La búsqueda no ha encontrado ningún archivo en «{CARPETA_AULA_INVENTADA}». '
                        'Escribe el nombre de la carpeta tal como está en el OneDrive del profesor.')
            comprobar('Carpetas (I-19): una revisión completa sin ningún archivo no vale: avisa con el nombre de la carpeta y no toca la foto ni las fechas',
                      r.get('ok') is False and r.get('motivo') == esperado and await ev('leerAjustes().then(a => a.avisoCarpetas)') == esperado
                      and antes is not None and await ev(estado) == antes, str(r))

            # 3) El caso del 7 nov: foto vacía, pero con las fechas de revisión puestas. Debe ser foto inicial (nada nuevo
            #    de golpe), y lo modificado en los últimos 7 días (también un .txt de la raíz de hoy) queda por revisar
            await ev('guardarAjuste({ carpetasRevisadasEl: "2026-11-07T10:00:00.000Z", carpetasRevisionCompletaEl: "2026-11-07T10:00:00.000Z", '
                     'carpetasFotoInicialEl: "2026-11-07T10:00:00.000Z", avisoCarpetas: null })')
            await poner_archivos(inventario + [reciente, txt_de_hoy])
            r = await ev(f'revisarCarpetas({{ ahora: "{T0}" }})') or {}
            nuevas = await ev('store.list("novedadesCarpetas")') or []
            comprobar('Carpetas (I-19): con la foto vacía y las fechas de revisión puestas, la revisión es foto inicial y nada sale como nuevo',
                      r.get('ok') is True and r.get('primeraVez') is True and nuevas == [] and await ev('leerAjustes().then(a => a.carpetasFotoInicialEl)') == T0,
                      f'{r} novedades={len(nuevas)}')
            lista = por_archivo(await pendientes())
            txt = lista.get(txt_de_hoy['id'], {})
            comprobar('Carpetas (I-19): en la foto inicial, lo modificado en los últimos 7 días (y el .txt de hoy en la raíz) queda por revisar; lo anterior, no',
                      sorted(lista) == sorted([reciente['id'], txt_de_hoy['id']]) and r.get('porRevisar') == 2
                      and txt.get('asignatura') == '(raíz)' and txt.get('nombre') == 'Nota de hoy inventada.txt' and txt.get('detectadoEl') == T0
                      and txt.get('id', '').startswith('p-') and 'revisadoEl' not in txt, json.dumps(list(lista.values()), ensure_ascii=False)[:400])

            # 4) Con la foto llena, si la búsqueda no trae nada: el mismo aviso y la foto intacta
            await poner_archivos([])
            antes = await ev(estado)
            r = await ev(f'revisarCarpetas({{ completa: true, ahora: "{T1}" }})') or {}
            comprobar('Carpetas (I-19): si la foto tenía archivos y la revisión completa no trae ninguno, avisa del nombre y la foto queda intacta',
                      r.get('ok') is False and r.get('motivo') == esperado and antes is not None and await ev(estado) == antes, str(r))

            # 5) Un .txt en la raíz con fecha de hace un año, nuevo para el panel: la lectura de cada vez no lo trae
            #    (afterDateTime), la revisión completa lo deja por revisar, con la fecha de detección
            antiguo = archivo_inventado(902, 'Avisos inventados.txt', ANTIGUA)
            await poner_archivos(inventario + [reciente, txt_de_hoy, antiguo])
            await ev(f'revisarCarpetas({{ ahora: "{T1}" }})')
            en_la_de_cada_vez = antiguo['id'] in por_archivo(await pendientes())
            r = await ev(f'revisarCarpetas({{ completa: true, ahora: "{T2}" }})') or {}
            p_antiguo = por_archivo(await pendientes()).get(antiguo['id'], {})
            comprobar('Carpetas (I-19): un .txt de la raíz con fecha antigua y nuevo para el panel: la revisión completa lo deja por revisar, con detectadoEl = esa revisión',
                      not en_la_de_cada_vez and r.get('ok') is True and p_antiguo.get('asignatura') == '(raíz)' and p_antiguo.get('detectadoEl') == T2
                      and p_antiguo.get('modificado') == ANTIGUA and 'revisadoEl' not in p_antiguo, f'{en_la_de_cada_vez} {json.dumps(p_antiguo, ensure_ascii=False)}')
            # Mismo momento de detección (T0) para los otros dos: van por nombre
            comprobar('Carpetas (I-19): la lista por revisar va del detectado más reciente al más antiguo (no por la fecha del archivo)',
                      await por_revisar() == [antiguo['id'], txt_de_hoy['id'], reciente['id']], str(await por_revisar()))

            # 6) Sigue por revisar tras «Marcar como visto», tras otra revisión completa y en una página recién abierta
            await ev(f'marcarNovedadesCarpetasVistas("{T3}")')
            await ev(f'revisarCarpetas({{ completa: true, ahora: "{T3}" }})')
            pestana_b, conexion_b = await abrir_otra_pestana(navegador_cdp, contexto, url + '#hoy', guiones)
            await esperar_panel_listo(pestana_b, url)
            await evaluar_o_nada(pestana_b, 'window.__latenciaMs = 1; window.__retrasoEventosMs = 5; 0')
            en_b = por_archivo(await pendientes(pestana_b)).get(antiguo['id'], {})
            comprobar('Carpetas (I-19): el archivo sigue por revisar tras «Marcar como visto», tras otra revisión completa y al abrir la página de nuevo',
                      en_b.get('detectadoEl') == T2 and 'revisadoEl' not in en_b and antiguo['id'] in (await por_revisar(pestana_b) or []),
                      json.dumps(en_b, ensure_ascii=False))

            # 7) Check y deshacer: solo cambia revisadoEl
            id_antiguo = p_antiguo.get('id')
            await ev(f'marcarPendienteCarpetasRevisado({json.dumps(id_antiguo)}, "{T4}")')
            marcado = por_archivo(await pendientes()).get(antiguo['id'], {})
            fuera = antiguo['id'] not in (await por_revisar() or [])
            await ev(f'deshacerPendienteCarpetasRevisado({json.dumps(id_antiguo)})')
            deshecho = por_archivo(await pendientes()).get(antiguo['id'], {})
            comprobar('Carpetas (I-19): el check pone revisadoEl (y sale de la lista); deshacer lo quita y el resto del documento no cambia',
                      marcado.get('revisadoEl') == T4 and fuera and 'revisadoEl' not in deshecho and bool(deshecho)
                      and {k: v for k, v in marcado.items() if k != 'revisadoEl'} == deshecho
                      and antiguo['id'] in (await por_revisar() or []), f'{marcado} {deshecho}')

            # 8) Dos dispositivos: B marca; A, con la foto sin ese archivo (desfasada), hace una revisión que lo vuelve a
            #    ver como nuevo. No deshace el check ni cambia la fecha de detección
            await evaluar_o_nada(pestana_b, f'marcarPendienteCarpetasRevisado({json.dumps(id_antiguo)}, "{T5}")')
            await A.esperar(600)
            await ev(f'store.get("snapshotCarpetas", "(raíz)").then(d => {{ delete d.archivos[{json.dumps(antiguo["id"])}]; return store.set("snapshotCarpetas", "(raíz)", d); }})')
            await ev(f'revisarCarpetas({{ completa: true, ahora: "{T5}" }})')
            await A.esperar(600)
            vuelto_a_ver = [n for n in await ev('store.list("novedadesCarpetas")') or [] if n['idArchivo'] == antiguo['id'] and n['tipo'] == 'nuevo']
            en_a = por_archivo(await pendientes()).get(antiguo['id'], {})
            en_b = por_archivo(await pendientes(pestana_b)).get(antiguo['id'], {})
            comprobar('Carpetas (I-19): si B marca y A vuelve a detectar el archivo (foto desfasada), el check se queda y la fecha de detección no cambia',
                      len(vuelto_a_ver) == 1 and en_a.get('revisadoEl') == T5 and en_b.get('revisadoEl') == T5 and en_a.get('detectadoEl') == T2,
                      f'{len(vuelto_a_ver)} {en_a} {en_b}')

            # 9) Renombrado, movido y borrado estando por revisar
            nuevos = [archivo_inventado(910 + n, f'Asignatura Dos/Tema/Pendiente {n} inventado.pdf', ANTIGUA) for n in range(3)]
            await poner_archivos(inventario + [reciente, txt_de_hoy, antiguo] + nuevos)
            await ev(f'revisarCarpetas({{ completa: true, ahora: "{T5}" }})')
            renombrado = nuevos[0] | {'ruta': 'Asignatura Dos/Tema/Pendiente cero renombrado.pdf'}
            movido = nuevos[1] | {'ruta': 'Asignatura Tres/Otro tema/Pendiente 1 inventado.pdf'}
            await poner_archivos(inventario + [reciente, txt_de_hoy, antiguo, renombrado, movido])
            await ev(f'revisarCarpetas({{ completa: true, ahora: "{T6}" }})')
            T6B = '2026-11-09T17:30:00.000Z'      # Desde el 11 nov, el borrado se da por eliminado en la segunda revisión seguida
            await ev(JS_FALTA_DESDE_AYER)         # I-22: y la primera falta tiene que ser de otro día
            await ev(f'revisarCarpetas({{ completa: true, ahora: "{T6B}" }})')
            lista = por_archivo(await pendientes())
            p0, p1, p2 = (lista.get(n['id'], {}) for n in nuevos)
            sin_revisar = await por_revisar() or []
            comprobar('Carpetas (I-19): por revisar y renombrado o movido = el mismo pendiente con el nombre y la ruta nuevos; borrado = sigue, con ausenteDesde',
                      p0.get('nombre') == 'Pendiente cero renombrado.pdf' and p0.get('detectadoEl') == T5
                      and p1.get('ruta') == 'Asignatura Tres/Otro tema/Pendiente 1 inventado.pdf' and p1.get('asignatura') == 'Asignatura Tres'
                      and p2.get('ausenteDesde') == T6B and all(n['id'] in sin_revisar for n in nuevos) and len(lista) == 6,
                      json.dumps([p0, p1, p2], ensure_ascii=False)[:500])
            await poner_archivos(inventario + [reciente, txt_de_hoy, antiguo, renombrado, movido, nuevos[2]])
            await ev('revisarCarpetas({ completa: true, ahora: "2026-11-09T18:00:00.000Z" })')
            vuelve = por_archivo(await pendientes()).get(nuevos[2]['id'], {})
            comprobar('Carpetas (I-19): si el archivo borrado vuelve (mismo id), deja de estar «ausente» y sigue por revisar con su fecha de detección',
                      bool(vuelve) and 'ausenteDesde' not in vuelve and vuelve.get('detectadoEl') == T5 and 'revisadoEl' not in vuelve,
                      json.dumps(vuelve, ensure_ascii=False))

            # 10) Retención (en la revisión completa): revisado hace más de 30 días = solo idArchivo y revisadoEl; además
            #     fuera de la carpeta hace más de 30 días = se borra; sin revisar = nunca se borra
            id_de = lambda archivo: f'p-{archivo["id"]}'   # Solo si falta (con el código anterior no hay documentos)
            lista = por_archivo(await pendientes())
            id_pendiente = lambda archivo: lista.get(archivo['id'], {}).get('id') or id_de(archivo)
            escrituras = [
                ('update', id_pendiente(reciente), {'revisadoEl': '2026-11-10T10:00:00.000Z'}),
                ('update', id_pendiente(txt_de_hoy), {'revisadoEl': '2026-12-15T10:00:00.000Z'}),
                ('update', id_pendiente(nuevos[2]), {'revisadoEl': '2026-11-10T10:00:00.000Z'}),
                ('set', 'p-inventado-ausente', {'idArchivo': 'ID-AUSENTE-SIN-REVISAR', 'nombre': 'Viejo.pdf', 'ruta': 'Viejo.pdf', 'asignatura': '(raíz)',
                                                'modificado': None, 'detectadoEl': '2026-09-01T10:00:00.000Z', 'ausenteDesde': '2026-09-10T10:00:00.000Z'})]
            for metodo, id_doc, campos in escrituras:
                await ev(f'store.{metodo}("pendientesCarpetas", {json.dumps(id_doc)}, {json.dumps(campos, ensure_ascii=False)})')
            await poner_archivos(inventario + [reciente, txt_de_hoy, antiguo, renombrado, movido])   # Se va nuevos[2] otra vez
            await ev('revisarCarpetas({ completa: true, ahora: "2026-11-11T10:00:00.000Z" })')           # Falta (faltaDesde)
            await ev('revisarCarpetas({ completa: true, ahora: "2026-11-12T10:00:00.000Z" })')           # Ausente desde el 12 nov
            await ev('revisarCarpetas({ completa: true, ahora: "2026-12-20T10:00:00.000Z" })')
            lista = por_archivo(await pendientes())
            compactado = lista.get(reciente['id'], {})
            comprobar('Carpetas (I-19): retención: revisado hace más de 30 días = solo id, idArchivo y revisadoEl; revisado y ausente más de 30 días = borrado; '
                      'sin revisar = se queda; revisado hace 5 días = intacto',
                      sorted(compactado) == ['id', 'idArchivo', 'revisadoEl'] and nuevos[2]['id'] not in lista and 'ID-AUSENTE-SIN-REVISAR' in lista
                      and lista.get(txt_de_hoy['id'], {}).get('nombre') == 'Nota de hoy inventada.txt', json.dumps(list(lista.values()), ensure_ascii=False)[:600])

            # 11) Cambiar la carpeta en Ajustes: foto inicial nueva, nada «eliminado» y los por revisar se quedan
            antes_pendientes = por_archivo(await pendientes())
            novedades_antes = len(await ev('store.list("novedadesCarpetas")') or [])
            otra = 'Aula Inventada 2031'
            await ev(f'guardarAjuste({{ carpetaAula: {json.dumps(otra)} }}).then(() => {{ window.__carpetas.raizDeVerdad = {json.dumps(otra)}; }})')
            await poner_archivos([archivo_inventado(800 + n, f'Asignatura Nueva/Tema/Otro {n}.pdf') for n in range(5)])
            r = await ev('revisarCarpetas({ ahora: "2026-12-20T11:00:00.000Z" })') or {}
            foto = await ev('store.list("snapshotCarpetas")') or []
            comprobar('Carpetas (I-19): al cambiar la carpeta en Ajustes, foto inicial nueva (solo la carpeta nueva), sin «eliminados» ni «nuevos», y los por revisar se quedan',
                      r.get('ok') is True and r.get('primeraVez') is True and [d['id'] for d in foto] == ['Asignatura Nueva']
                      and len(await ev('store.list("novedadesCarpetas")') or []) == novedades_antes and por_archivo(await pendientes()) == antes_pendientes, str(r))

            # 12) Copia de seguridad, consola y errores (en una sola comprobación: las dos últimas cosas ya se cumplían antes)
            consola = '|'.join(A.consola)
            errores = [e for e in errores_canvas(A) if 'No se han podido leer las carpetas' not in str(e)]
            comprobar('Carpetas (I-19): los archivos por revisar van en la copia de seguridad; la consola no escribe nombres ni rutas, y sin errores de JavaScript',
                      await ev('leerTodasLasColecciones().then(c => Array.isArray(c.pendientesCarpetas) && c.pendientesCarpetas.length > 0)') is True
                      and 'Persona Inventada' not in consola and 'inventad' not in consola.lower() and not errores, str(errores[:3]))
        finally:
            await conexion_a.close()
            if conexion_b:
                await conexion_b.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


async def probar_carpetas_pasada_recientes(nav, url=URL_PANEL):
    """I-19, lo que salió el 10 nov con la carpeta real (todo inventado): la búsqueda sin fecha no devolvía dos .txt de
    la raíz que sí salían pidiendo lo reciente, y el totalResultCount era mayor que lo leído. La revisión completa hace
    además una pasada con afterDateTime de hace 14 días, y si el total es mayor que lo leído, avisa y no da nada por
    eliminado. Los momentos se pasan a revisarCarpetas: no depende del día en que se ejecuta."""
    T0 = '2026-11-10T09:00:00.000Z'                       # Foto inicial
    T1 = '2026-11-10T12:00:00.000Z'                       # Revisión completa forzada
    T2 = '2026-11-11T09:00:00.000Z'                       # Otra revisión completa, con el total mayor que lo leído
    HACE_14_DIAS_T1 = '2026-10-26T00:00:00Z'               # T1 menos 15 días, a medianoche UTC (desde el 11 nov)
    inventario = inventario_inventado(30)                 # Fecha 2026-11-01: más de 7 días antes de T0
    nuevo_txt = archivo_inventado(910, 'Nuevo inventado.txt', '2026-11-09T07:32:00Z')        # Raíz, de ayer
    erratas = archivo_inventado(911, 'Erratas inventadas.txt', '2026-10-13T06:48:39Z')      # Raíz, ya en la foto
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, [JS_BASE_DOS_DISPOSITIVOS, js_conector_carpetas([])])
        try:
            ev = lambda expresion: evaluar_o_nada(A, expresion)
            poner = lambda lista, ocultos=(), de_mas=0: ev(
                f'Object.assign(window.__carpetas, {{ archivos: {json.dumps(lista, ensure_ascii=False)}, ocultosSinFecha: {json.dumps(list(ocultos))}, '
                f'totalDeMas: {de_mas}, llamadas: [] }}); 0')
            foto = lambda: ev('leerFotoCarpetas()')
            eliminados = lambda: ev('store.list("novedadesCarpetas").then(l => l.filter(n => n.tipo === "eliminado").map(n => n.idArchivo))')
            await ev(f'window.__latenciaMs = 1; window.__retrasoEventosMs = 5; guardarAjuste({{ carpetaAula: {json.dumps(CARPETA_AULA_INVENTADA)} }})')
            await A.esperar(300)

            # 1) Foto inicial: la búsqueda sin fecha no trae el .txt de ayer de la raíz; la de recientes, sí. Pide las dos
            #    pasadas y el .txt entra en la foto y queda por revisar (menos de 7 días)
            await poner(inventario + [nuevo_txt, erratas], ocultos=[nuevo_txt['id']])
            r = await ev(f'revisarCarpetas({{ ahora: "{T0}" }})') or {}
            llamadas = await ev('window.__carpetas.llamadas') or []
            por_revisar = await ev('store.list("pendientesCarpetas").then(l => pendientesCarpetasPorRevisar(l).map(d => d.idArchivo))') or []
            comprobar('Carpetas (I-19, pasada de recientes): en la foto inicial, un .txt de la raíz que la búsqueda sin fecha no trae entra por la de recientes y queda por revisar',
                      r.get('ok') is True and r.get('primeraVez') is True and nuevo_txt['id'] in (await foto() or {})
                      and por_revisar == [nuevo_txt['id']], f'{r} {por_revisar} {len(llamadas)} llamadas')

            # 2) La revisión completa pide la lectura sin fecha y después la de los últimos 14 días, las dos paginadas
            await poner(inventario + [nuevo_txt, erratas])
            r = await ev(f'revisarCarpetas({{ completa: true, ahora: "{T1}" }})') or {}
            llamadas = await ev('window.__carpetas.llamadas') or []
            fechas = [l.get('afterDateTime') for l in llamadas]
            comprobar('Carpetas (I-19, pasada de recientes): la revisión completa pide la lectura sin fecha y otra con afterDateTime de hace 14 días',
                      r.get('ok') is True and r.get('completa') is True and None in fechas and HACE_14_DIAS_T1 in fechas
                      and fechas.index(None) < fechas.index(HACE_14_DIAS_T1) and set(fechas) == {None, HACE_14_DIAS_T1}
                      and all(l.get('query') == '*' and l.get('limit') == 50 for l in llamadas), json.dumps(llamadas, ensure_ascii=False)[:400])

            # 3) Un .txt de la raíz que ya estaba en la foto, modificado hoy, que la búsqueda sin fecha ya no trae: no sale
            #    «eliminado», sigue en la foto con su fecha nueva
            erratas_hoy = erratas | {'modificado': '2026-11-10T08:07:00Z'}
            await poner(inventario + [nuevo_txt, erratas_hoy], ocultos=[erratas['id']])
            r = await ev(f'revisarCarpetas({{ completa: true, ahora: "{T1}" }})') or {}
            en_foto = (await foto() or {}).get(erratas['id']) or {}
            comprobar('Carpetas (I-19, pasada de recientes): un .txt de la raíz que solo trae la pasada de recientes no sale «eliminado» y sigue en la foto con su fecha nueva',
                      r.get('ok') is True and erratas['id'] not in (await eliminados() or []) and en_foto.get('modificado') == '2026-11-10T08:07:00Z',
                      f'{r} {en_foto} {await eliminados()}')

            # 4) El lector: 300 archivos y la búsqueda dice 321 (menos de un 10 % de diferencia): avisa con los dos números
            await poner(inventario_inventado(300), de_mas=21)
            r = await ev('fuentes.leerCarpetas({})') or {}
            comprobar('Carpetas (I-19, recuento): si totalResultCount (321) es mayor que los archivos distintos leídos (300), la lectura vale pero avisa con los dos números',
                      r.get('ok') is True and len(r.get('archivos') or []) == 300 and r.get('faltanArchivos') is True
                      and r.get('aviso') == 'Llegaron 300 archivos y la búsqueda decía 321; puede faltar alguno (solo se da por eliminado lo que falta otro día y no está en su carpeta).',
                      str({k: r.get(k) for k in ('ok', 'entradas', 'total', 'faltanArchivos', 'aviso')}))

            # 5) Con ese aviso activo, un archivo que no llega en la revisión completa no se da por eliminado: se queda
            #    tal cual en la foto, y el aviso sale en Estado de las fuentes
            falta = inventario[5]
            await poner([a for a in inventario if a['id'] != falta['id']] + [nuevo_txt, erratas_hoy], de_mas=1)
            r = await ev(f'revisarCarpetas({{ completa: true, ahora: "{T2}" }})') or {}
            sigue = (await foto() or {}).get(falta['id']) or {}
            comprobar('Carpetas (I-19, recuento): con el total mayor que lo leído, un archivo que no llega no sale «eliminado» y se queda tal cual en la foto, con el aviso',
                      r.get('ok') is True and falta['id'] not in (await eliminados() or []) and sigue.get('ruta') == falta['ruta']
                      and (r.get('aviso') or '').startswith('Llegaron 31 archivos y la búsqueda decía 32')
                      and (await ev('leerAjustes().then(a => a.avisoRecuentoCarpetas)') or '').startswith('Llegaron 31 archivos'),
                      f'{r} {sigue} {await eliminados()}')
        finally:
            await conexion_a.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


async def probar_botones_de_lectura_al_repintar(nav, url=URL_PANEL, fecha_simulada=None):
    """La carrera del 10 nov, de forma determinista: un repintado que construyó la página ANTES de que empezara una
    lectura la pone DESPUÉS, con «Revisión completa» activo (y al revés al terminar). Para colocar la lectura justo en
    ese hueco se envuelve hayDatosGuardados, que es lo último que espera pintarPagina antes de poner el HTML."""
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [JS_BASE_DOS_DISPOSITIVOS, js_conector_carpetas([])]
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, guiones)
        try:
            ev = lambda expresion: evaluar_o_nada(A, expresion)
            await ev(f'window.__latenciaMs = 1; window.__retrasoEventosMs = 5; guardarAjuste({{ carpetaAula: {json.dumps(CARPETA_AULA_INVENTADA)} }})')
            await ev('location.hash = "#estudios/fuentes"; 0')
            await esperar_hasta(A, '!!document.querySelector(\'[data-accion="revision-completa-carpetas"]\')', 5000)
            await A.esperar(500)
            # Repinta con «algo» metido en el hueco entre construir la vista y ponerla; devuelve el estado de los botones
            # justo al terminar ese pintado (antes del repintado que programa la barra, que va en el siguiente fotograma)
            en_el_hueco = lambda accion: ev(f'''(async () => {{
                const original = hayDatosGuardados;
                hayDatosGuardados = async () => {{ hayDatosGuardados = original; {accion}; return original(); }};
                await pintarPagina();
                const boton = document.querySelector('[data-accion="revision-completa-carpetas"]');
                const otros = [...document.querySelectorAll('[data-accion="leer-canvas"], [data-accion="csv-excel"]')];
                return {{ lectura: hayLecturaEnCurso(), revisionCompleta: boton ? boton.disabled : null, otros: otros.map((b) => b.disabled) }};
            }})()''')
            empieza = await en_el_hueco('empezarBarraSincronizacion(["carpetas"])') or {}
            comprobar('Barra (carrera al repintar): si la lectura empieza mientras se pinta la página, «Revisión completa» y los demás botones de leer quedan desactivados',
                      empieza.get('lectura') is True and empieza.get('revisionCompleta') is True and all(empieza.get('otros') or [False]), str(empieza))
            termina = await en_el_hueco('terminarBarraSincronizacion()') or {}
            comprobar('Barra (carrera al repintar): si la lectura termina mientras se pinta la página, «Revisión completa» y los demás vuelven a estar activos',
                      termina.get('lectura') is False and termina.get('revisionCompleta') is False and termina.get('otros') and not any(termina['otros']), str(termina))
            errores = errores_canvas(A)
            comprobar('Barra (carrera al repintar): sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await conexion_a.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


async def probar_carpetas_after_date_time_medianoche(nav, url=URL_PANEL):
    """I-19, 11 nov (todo inventado): con afterDateTime con hora y milisegundos la búsqueda real devolvía un conjunto
    reducido y cambiante; a medianoche UTC, el completo. El conector simulado quita unos archivos si la hora no es
    00:00:00. Los momentos se pasan a revisarCarpetas: no depende del día en que se ejecuta."""
    T0 = '2026-11-10T10:00:00.000Z'                       # Foto inicial (y revisión completa del día)
    T1 = '2026-11-10T18:53:59.022Z'                       # Revisión completa forzada, con hora y milisegundos
    T2 = '2026-11-10T20:30:00.000Z'                       # Lectura de entre medias, el mismo día
    inventario = inventario_inventado(30)
    txt_raiz = archivo_inventado(920, 'Nuevo inventado.txt', '2026-11-09T07:32:34Z')        # Solo en la pasada de recientes
    de_hoy = archivo_inventado(921, 'Asignatura Uno/Tema/De hoy inventado.pdf', '2026-11-10T19:00:00Z')
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, [JS_BASE_DOS_DISPOSITIVOS, js_conector_carpetas([])])
        try:
            ev = lambda expresion: evaluar_o_nada(A, expresion)
            poner = lambda lista, ocultos=(), reducido=(): ev(
                f'Object.assign(window.__carpetas, {{ archivos: {json.dumps(lista, ensure_ascii=False)}, ocultosSinFecha: {json.dumps(list(ocultos))}, '
                f'reducidoConHora: {json.dumps(list(reducido))}, llamadas: [] }}); 0')
            await ev(f'window.__latenciaMs = 1; window.__retrasoEventosMs = 5; guardarAjuste({{ carpetaAula: {json.dumps(CARPETA_AULA_INVENTADA)} }})')
            await A.esperar(300)
            await poner(inventario)
            await ev(f'revisarCarpetas({{ ahora: "{T0}" }})')

            # 1) El lector manda afterDateTime a medianoche UTC del mismo día, sin milisegundos
            await poner(inventario)
            await ev('fuentes.leerCarpetas({ desde: "2026-10-27T18:53:59.022Z" })')
            fechas = [l.get('afterDateTime') for l in await ev('window.__carpetas.llamadas') or []]
            comprobar('Carpetas (I-19, 11 nov): el lector manda afterDateTime a medianoche UTC del mismo día («2026-10-27T00:00:00Z»)',
                      fechas == ['2026-10-27T00:00:00Z'], str(fechas))

            # 2) Revisión completa a las 18:53:59.022: un .txt de la raíz que solo sale en la pasada de recientes, y que
            #    la búsqueda pierde si la hora no es 00:00, entra en la foto y queda por revisar
            await poner(inventario + [txt_raiz], ocultos=[txt_raiz['id']], reducido=[txt_raiz['id']])
            r = await ev(f'revisarCarpetas({{ completa: true, ahora: "{T1}" }})') or {}
            por_revisar = await ev('store.list("pendientesCarpetas").then(l => pendientesCarpetasPorRevisar(l).map(d => d.idArchivo))') or []
            comprobar('Carpetas (I-19, 11 nov): en la revisión completa, un .txt de la raíz que la búsqueda pierde con hora entra por la pasada de recientes y queda por revisar',
                      r.get('ok') is True and txt_raiz['id'] in (await ev('leerFotoCarpetas()') or {}) and txt_raiz['id'] in por_revisar,
                      f'{r} {por_revisar} {[l.get("afterDateTime") for l in await ev("window.__carpetas.llamadas") or []]}')

            # 3) Lectura de entre medias (última revisión menos 2 h): un archivo de hoy que la búsqueda pierde con hora, entra
            await poner(inventario + [txt_raiz, de_hoy], reducido=[de_hoy['id']])
            r = await ev(f'revisarCarpetas({{ ahora: "{T2}" }})') or {}
            fechas = [l.get('afterDateTime') for l in await ev('window.__carpetas.llamadas') or []]
            comprobar('Carpetas (I-19, 11 nov): la lectura de entre medias pide afterDateTime a medianoche y trae el archivo de hoy que con hora se perdía',
                      r.get('ok') is True and r.get('completa') is False and fechas == ['2026-11-10T00:00:00Z']
                      and de_hoy['id'] in (await ev('leerFotoCarpetas()') or {}), f'{r} {fechas}')
        finally:
            await conexion_a.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


async def probar_fecha_con_anio(nav, url=URL_PANEL):
    """M-07, paso 1 (todo inventado): las fechas de Estudios («4 nov a las 18:22») llevan el año cuando no es el de hoy
    en Madrid. Sin él, un archivo del curso pasado parecía de este. El reloj se simula: no depende del día real."""
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, [JS_BASE_DOS_DISPOSITIVOS, js_conector_carpetas([])])
        try:
            ev = lambda expresion: evaluar_o_nada(A, expresion)
            formatear = lambda ahora, momento: ev(
                f'(() => {{ simularMomento("{ahora}"); return formatearMomentoEnMadrid("{momento}"); }})()')

            # 1) Del mismo año, sin año (como hasta ahora)
            mismo = await formatear('2030-11-10T09:00:00Z', '2030-11-04T17:22:00Z')
            comprobar('Fecha con año (M-07): una fecha de este año sale sin año («4 nov a las 18:22»)',
                      mismo == '4 nov a las 18:22', str(mismo))

            # 2) De otro año, con el año entre el mes y la hora
            otro = await formatear('2030-11-10T09:00:00Z', '2029-11-26T09:30:00Z')
            comprobar('Fecha con año (M-07): una fecha de otro año lleva el año («26 nov 2029 a las 10:30»)',
                      otro == '26 nov 2029 a las 10:30', str(otro))

            # 3) El año es el de Madrid: el 31 dic a las 23:30 UTC ya es el 1 ene allí, y el «hoy» también
            nochevieja = [await formatear('2031-01-01T08:00:00Z', '2030-12-31T23:30:00Z'),
                          await formatear('2030-12-31T23:30:00Z', '2030-12-31T22:30:00Z')]
            comprobar('Fecha con año (M-07): el año se cuenta en la hora de Madrid (lo de las 00:30 del 1 ene es de este año; lo de las 23:30 del 31 dic, del anterior)',
                      nochevieja == ['1 ene a las 00:30', '31 dic 2030 a las 23:30'], str(nochevieja))

            # 4) Se ve en la tarjeta: un archivo por revisar con fecha del año pasado
            await ev(f'''(async () => {{ simularMomento("2030-11-10T09:00:00Z");
                await guardarAjuste({{ carpetaAula: {json.dumps(CARPETA_AULA_INVENTADA)} }});
                await store.update("pendientesCarpetas", "p-anio-inventado", {{ idArchivo: "anio-inventado", nombre: "Del curso pasado.pdf",
                  ruta: "Asignatura Uno/Del curso pasado.pdf", asignatura: "Asignatura Uno", modificado: "2029-11-26T09:30:00Z",
                  detectadoEl: "2030-11-10T08:00:00Z" }});
                location.hash = "#estudios/fuentes"; }})()''')
            await esperar_hasta(A, '!!document.querySelector(".pendiente-carpetas")', 5000)
            texto = await ev('(document.querySelector(".pendiente-carpetas") || {}).textContent || ""') or ''
            comprobar('Fecha con año (M-07): en «Por revisar», la fecha del archivo del año pasado lleva el año y la de detección no',
                      'Fecha del archivo: 26 nov 2029 a las 10:30' in texto and 'Detectado el 10 nov a las 09:00' in texto,
                      ' '.join(texto.split()))
        finally:
            await conexion_a.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


# Recibe un selector (dentro de la tarjeta t); devuelve, si se ve, su texto, su color, si es naranja o azul y su icono
# («info» = círculo con la «i», «aviso» = triángulo). Se usa en probar_recuento_en_azul.
JS_COMO_SE_VE = '''((t, selector) => {
    const color = (v) => (i => (i.style.color = `var(${v})`, getComputedStyle(i).color))(document.body.appendChild(document.createElement("i")));
    return [...t.querySelectorAll(selector)].filter(e => e.getClientRects().length > 0).map(e => ({
      texto: e.innerText.trim(),
      naranja: getComputedStyle(e).color === color("--naranja-texto"),
      azul: getComputedStyle(e).color === color("--azul-texto"),
      icono: e.querySelector("svg circle") ? "info" : (e.querySelector("svg path[d^='M12 3l10 18']") ? "aviso" : null) }));
  })'''


async def probar_cabecera_novedades_movil(nav, url=URL_PANEL):
    """Etapa 12 B (todo inventado): a 390 px, la cabecera de «Novedades en las carpetas» con novedades deja el título, su
    punto de sección y el contador juntos. Antes el punto caía solo a una línea y el contador a otra, sueltos. Si no
    caben, se parte el título. Sin desborde horizontal."""
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, [JS_BASE_DOS_DISPOSITIVOS, js_conector_carpetas([])])
        try:
            ev = lambda expresion: evaluar_o_nada(A, expresion)
            await A.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
            await ev('location.hash = "#estudios/fuentes"; 0')
            await esperar_hasta(A, '!!document.querySelector("#texto-estado-carpetas")', 5000)
            await A.esperar(500)
            # La tarjeta real (con una novedad sin ver y la carpeta puesta) se monta y se mide de una vez: si no, la página puede repintarse entre medias
            medida = await ev('''(() => { const ahora = new Date().toISOString(), huecoPrueba = document.createElement("div");
                huecoPrueba.id = "hueco-prueba-cabecera";
                huecoPrueba.innerHTML = htmlNovedadesCarpetas([{ id: "n1", tipo: "nuevo", idArchivo: "X1", nombre: "a.pdf", ruta: "Asignatura Uno/a.pdf",
                    asignatura: "Asignatura Uno", modificado: ahora, detectadaEl: ahora }], { carpetaAula: "Aula inventada" }, [], new Map());
                document.querySelector("#contenido").prepend(huecoPrueba); prepararTarjetaPlegable(huecoPrueba.firstElementChild);
                const cabecera = document.querySelector("#hueco-prueba-cabecera .tarjeta-cabecera-texto");
                const titulo = cabecera.querySelector("h2"), contador = cabecera.querySelector(".contador-texto");
                const rangoTexto = document.createRange(); rangoTexto.selectNodeContents(titulo.lastChild.nodeType === 3 ? titulo.lastChild : titulo.firstChild);
                const cajaTitulo = titulo.getBoundingClientRect(), cajaContador = contador.getBoundingClientRect(), cajaTexto = rangoTexto.getBoundingClientRect();
                return { alturaTitulo: Math.round(cajaTitulo.height), alturaTexto: Math.round(cajaTexto.height),
                         bajoTitulo: Math.round(cajaContador.top - cajaTitulo.bottom), scrollAncho: document.documentElement.scrollWidth,
                         ancho: document.documentElement.clientWidth }; })()''') or {}
            # El punto no ocupa línea propia (el título mide lo que su texto) y el contador no queda debajo del título
            comprobar('Cabecera de «Novedades en las carpetas» a 390 px (Etapa 12 B): título, punto y contador en la misma fila (el punto no cae solo) y sin desborde',
                      bool(medida) and medida['alturaTitulo'] <= medida['alturaTexto'] + 1 and medida['bajoTitulo'] < 0
                      and medida['scrollAncho'] <= medida['ancho'], str(medida))
            await A.enviar('Emulation.clearDeviceMetricsOverride')
        finally:
            await conexion_a.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


async def probar_recuento_en_azul(nav, url=URL_PANEL):
    """M-07, paso 2 (todo inventado): el recuento de carpetas y «Hay novedades sin ver» son información, no piden
    atención: van en azul y con la «i» en un círculo (data-info-plegada), no en naranja con el triángulo. El naranja
    queda para los fallos y para «N archivos por revisar». No depende del día: los momentos son fijos."""
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, [JS_BASE_DOS_DISPOSITIVOS, js_conector_carpetas([])])
        try:
            ev = lambda expresion: evaluar_o_nada(A, expresion)
            como_se_ve = lambda clave, selector: ev(f'{JS_COMO_SE_VE}({js_tarjeta(clave)}, {json.dumps(selector)})')
            cabecera = '.tarjeta-cabecera .aviso-plegada, .tarjeta-cabecera .info-plegada'

            # Pone la tarjeta plegada o abierta (sin tocar lo guardado si ya está como se pide) y espera
            async def plegar(clave, plegada):
                await ev(f'''(t => {{ const b = t.querySelector(".boton-plegar");
                    if ((b.getAttribute("aria-expanded") === "false") !== {str(plegada).lower()}) b.click(); }})({js_tarjeta(clave)}); 0''')
                await A.esperar(300)

            # Vuelve a pintar Estudios con los ajustes que se pasan y espera a la tarjeta
            async def pintar(ajustes):
                await ev(f'guardarAjuste({json.dumps(ajustes)}).then(() => {{ location.hash = "#estudios/fuentes"; programarRepintado(); }})')
                await esperar_hasta(A, f'!!{js_tarjeta("estado-fuentes")}', 5000)
                await A.esperar(500)

            recuento = 'Llegaron 283 archivos y la búsqueda decía 312; puede faltar alguno.'
            await pintar({'carpetaAula': CARPETA_AULA_INVENTADA, 'avisoRecuentoCarpetas': recuento})

            # 1) Estado de las fuentes plegada, solo con el recuento: en azul, con la «i», y nada en naranja
            await plegar('estado-fuentes', True)
            vistos = await como_se_ve('estado-fuentes', cabecera) or []
            comprobar('Recuento en azul (M-07): «Estado de las fuentes» plegada dice «Recuento de carpetas» en azul, con la «i» y sin nada naranja',
                      vistos == [{'texto': 'Recuento de carpetas', 'naranja': False, 'azul': True, 'icono': 'info'}], str(vistos))

            # 2) Con un fallo además: primero el aviso naranja con el triángulo, luego la información azul
            await pintar({'avisoCanvas': 'Hay que volver a conectar Google Calendar (inventado).'})
            await plegar('estado-fuentes', True)
            vistos = await como_se_ve('estado-fuentes', cabecera) or []
            comprobar('Recuento en azul (M-07): con un fallo además, salen los dos, primero el naranja (triángulo) y luego el azul («i»)',
                      [(v['texto'], v['naranja'], v['azul'], v['icono']) for v in vistos]
                      == [('Falló la lectura de Canvas', True, False, 'aviso'), ('Recuento de carpetas', False, True, 'info')], str(vistos))

            # 3) Desplegada: lo corto se oculta y la línea «Carpetas, recuento» sale en azul con la «i»
            await plegar('estado-fuentes', False)
            corto = await como_se_ve('estado-fuentes', cabecera) or []
            linea = await como_se_ve('estado-fuentes', '#recuento-carpetas-fuentes') or []
            comprobar('Recuento en azul (M-07): desplegada, lo corto no se ve y «Carpetas, recuento: …» sale en azul con la «i»',
                      corto == [] and linea == [{'texto': f'Carpetas, recuento: {recuento}', 'naranja': False, 'azul': True, 'icono': 'info'}],
                      f'{corto} {linea}')

            # 4) «Sincronizar ahora» sigue sin esperar a la × por el recuento (solo por el fallo)
            pide = [await ev('sincronizacionPideAtencion()')]
            await pintar({'avisoCanvas': None})
            pide.append(await ev('sincronizacionPideAtencion()'))
            comprobar('Recuento en azul (M-07): «Sincronizar ahora» espera a la × por el fallo, pero no por el recuento',
                      pide == [True, False], str(pide))

            # 5) Plegadas: «Hay archivos sin revisar» (v30; antes «N archivos por revisar») en naranja con el triángulo; «Hay novedades sin ver» en azul con la «i».
            #    Desde el paso 3 de M-07, cada cosa en su tarjeta: «Por revisar» y «Novedades»
            await ev('''Promise.all([
                store.update("pendientesCarpetas", "p-azul-inventado", { idArchivo: "azul-inventado", nombre: "Tema inventado.pdf",
                  ruta: "Asignatura Uno/Tema inventado.pdf", asignatura: "Asignatura Uno", modificado: "2026-11-10T08:00:00Z",
                  detectadoEl: "2026-11-10T09:00:00Z" }),
                store.update("novedadesCarpetas", "n-azul-inventada", { tipo: "modificado", idArchivo: "otro-inventado",
                  nombre: "Otro inventado.pdf", ruta: "Asignatura Dos/Otro inventado.pdf", asignatura: "Asignatura Dos",
                  modificado: "2026-11-10T08:30:00Z", detectadaEl: "2026-11-10T09:00:00Z" })]).then(() => 0)''')
            await pintar({})
            await esperar_hasta(A, f'!!{js_tarjeta("novedades-carpetas")}?.querySelector(".info-plegada")', 5000)
            await plegar('novedades-carpetas', True)
            await plegar('por-revisar-carpetas', True)
            vistos = [v for clave in ('por-revisar-carpetas', 'novedades-carpetas') for v in (await como_se_ve(clave, cabecera) or [])]
            comprobar('Recuento en azul (M-07): plegadas, «Por revisar» dice «Hay archivos sin revisar» en naranja (triángulo) y Novedades «Hay novedades sin ver» en azul («i»)',
                      [(v['texto'], v['naranja'], v['azul'], v['icono']) for v in vistos]
                      == [('Hay archivos sin revisar', True, False, 'aviso'), ('Hay novedades sin ver', False, True, 'info')], str(vistos))
            errores = errores_canvas(A)
            comprobar('Recuento en azul (M-07): sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await conexion_a.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)

async def probar_carpetas_falta_dos_revisiones(nav, url=URL_PANEL):
    """I-19, 11 nov (todo inventado): un archivo solo sale «eliminado» si falta en DOS revisiones completas seguidas
    (faltaDesde en la foto); el aviso del recuento ya no lo bloquea todo y sale en la cabecera plegada de Estado de las
    fuentes. Los momentos se pasan a revisarCarpetas: no depende del día en que se ejecuta."""
    R = ['2026-11-12T09:00:00.000Z', '2026-11-13T09:00:00.000Z', '2026-11-14T09:00:00.000Z', '2026-11-15T09:00:00.000Z']
    inventario = inventario_inventado(30)
    borrado, a_ratos, quieto = inventario[3], inventario[7], inventario[11]
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, [JS_BASE_DOS_DISPOSITIVOS, js_conector_carpetas([])])
        try:
            ev = lambda expresion: evaluar_o_nada(A, expresion)
            sin = lambda *quitar: [a for a in inventario if a['id'] not in {q['id'] for q in quitar}]
            poner = lambda lista, de_mas=0: ev(f'Object.assign(window.__carpetas, {{ archivos: {json.dumps(lista)}, totalDeMas: {de_mas}, llamadas: [] }}); 0')
            foto = lambda: ev('leerFotoCarpetas()')
            eliminados = lambda: ev('store.list("novedadesCarpetas").then(l => l.filter(n => n.tipo === "eliminado").map(n => n.idArchivo).sort())')
            await ev(f'window.__latenciaMs = 1; window.__retrasoEventosMs = 5; guardarAjuste({{ carpetaAula: {json.dumps(CARPETA_AULA_INVENTADA)} }})')
            await A.esperar(300)
            await poner(inventario)
            await ev('revisarCarpetas({ ahora: "2026-11-11T09:00:00.000Z" })')            # Foto inicial

            # a) Borrado de verdad, con el aviso del recuento en TODAS las revisiones (total siempre mayor): en la primera no
            #    sale eliminado (faltaDesde); en la segunda seguida, sí
            await poner(sin(borrado), de_mas=3)
            r1 = await ev(f'revisarCarpetas({{ completa: true, ahora: "{R[0]}" }})') or {}
            tras_1 = (await foto() or {}).get(borrado['id']) or {}
            el_1 = await eliminados() or []
            r2 = await ev(f'revisarCarpetas({{ completa: true, ahora: "{R[1]}" }})') or {}
            comprobar('Carpetas (I-19, dos revisiones): un archivo borrado de verdad, con el aviso del recuento en todas las revisiones, sale eliminado en la segunda revisión completa seguida',
                      bool(r1.get('aviso')) and bool(r2.get('aviso')) and tras_1.get('faltaDesde') == R[0] and el_1 == []
                      and await eliminados() == [borrado['id']] and borrado['id'] not in (await foto() or {}),
                      f'{tras_1} {el_1} {r2} {await eliminados()}')

            # b) Falta una vez, sin aviso: no sale eliminado, sigue en la foto con faltaDesde, y el aviso de la revisión lo dice
            await poner(sin(borrado, quieto))
            r = await ev(f'revisarCarpetas({{ completa: true, ahora: "{R[2]}" }})') or {}
            en_foto = (await foto() or {}).get(quieto['id']) or {}
            texto = await ev(f'describirRevisionCarpetas({json.dumps(r)})') or ''
            comprobar('Carpetas (I-19, dos revisiones): un archivo que falta una vez (sin aviso del recuento) no sale eliminado, sigue en la foto con faltaDesde y la revisión lo dice',
                      r.get('ok') is True and not r.get('aviso') and quieto['id'] not in (await eliminados() or []) and en_foto.get('faltaDesde') == R[2]
                      and en_foto.get('ruta') == quieto['ruta']
                      and '1 archivo no ha llegado; si otro día sigue sin llegar y no está en su carpeta, se dará por eliminado.' in texto, f'{en_foto} {texto}')

            # d) Una lectura de entre medias (no completa) no toca faltaDesde ni da nada por eliminado
            r = await ev(f'revisarCarpetas({{ ahora: "{R[2].replace("09:00", "11:00")}" }})') or {}
            en_foto = (await foto() or {}).get(quieto['id']) or {}
            comprobar('Carpetas (I-19, dos revisiones): una lectura de entre medias no toca faltaDesde ni da nada por eliminado',
                      r.get('ok') is True and r.get('completa') is False and en_foto.get('faltaDesde') == R[2]
                      and quieto['id'] not in (await eliminados() or []), f'{r} {en_foto}')

            # c) Falta, vuelve, falta: nunca sale eliminado (al volver pierde faltaDesde)
            await poner(sin(borrado, a_ratos))
            await ev(f'revisarCarpetas({{ completa: true, ahora: "{R[3]}" }})')            # quieto vuelve; a_ratos falta
            vuelto = (await foto() or {}).get(quieto['id']) or {}
            await poner(sin(borrado))
            await ev('revisarCarpetas({ completa: true, ahora: "2026-11-16T09:00:00.000Z" })')   # a_ratos vuelve
            await poner(sin(borrado, a_ratos))
            await ev('revisarCarpetas({ completa: true, ahora: "2026-11-17T09:00:00.000Z" })')   # a_ratos falta otra vez
            otra_vez = (await foto() or {}).get(a_ratos['id']) or {}
            comprobar('Carpetas (I-19, dos revisiones): falta, vuelve y falta: nunca sale eliminado (al volver pierde faltaDesde)',
                      bool(vuelto) and 'faltaDesde' not in vuelto and otra_vez.get('faltaDesde') == '2026-11-17T09:00:00.000Z'
                      and a_ratos['id'] not in (await eliminados() or []) and quieto['id'] not in (await eliminados() or []), f'{vuelto} {otra_vez}')

            # e) «Estado de las fuentes» plegada dice «Recuento de carpetas» si el último recuento avisó
            await ev('guardarAjuste({ avisoRecuentoCarpetas: "Llegaron 283 archivos y la búsqueda decía 312; puede faltar alguno." })')
            await ev('location.hash = "#estudios/fuentes"; 0')
            await esperar_hasta(A, f'!!{js_tarjeta("estado-fuentes")}', 5000)
            await A.esperar(500)
            await ev(f'(t => {{ const b = t.querySelector(".boton-plegar"); if (b.getAttribute("aria-expanded") !== "false") b.click(); }})({js_tarjeta("estado-fuentes")}); 0')
            await A.esperar(400)
            plegada = await ev(f'''(t => ({{ expandida: t.querySelector(".boton-plegar").getAttribute("aria-expanded"),
                aviso: (a => a && a.getClientRects().length > 0 ? a.innerText.trim() : null)(t.querySelector(".tarjeta-cabecera .info-plegada")) }}))({js_tarjeta("estado-fuentes")})''') or {}
            comprobar('Carpetas (I-19, recuento): «Estado de las fuentes» plegada dice «Recuento de carpetas» en su cabecera',
                      plegada.get('expandida') == 'false' and 'Recuento de carpetas' in (plegada.get('aviso') or ''), str(plegada))
            errores = errores_canvas(A)
            comprobar('Carpetas (I-19, dos revisiones): sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await conexion_a.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


AVISO_LISTADO_FALLIDO = 'No se ha podido listar una carpeta del aula con el conector.'   # console.error esperado (sin datos)


def carpeta_de(archivo):
    """La carpeta relativa a la del aula donde está un archivo inventado ('' = la raíz)."""
    return '/'.join(archivo['ruta'].split('/')[:-1])


async def probar_carpetas_eliminado_con_listado(nav, url=URL_PANEL):
    """I-22, 14 nov (todo inventado): la búsqueda deja fuera archivos que siguen existiendo. «Eliminado» solo si falta
    en revisiones completas de dos días distintos Y no está en el listado de su carpeta (read_resource sobre la carpeta,
    sin el índice). Si el listado falla, no se decide nada; si la carpeta no existe, sí. Los dados por eliminados que
    siguen ahí (o vuelven) se recuperan sin salir como nuevos. Los momentos se pasan a revisarCarpetas."""
    D0, D1, D1B = '2026-11-11T09:00:00.000Z', '2026-11-12T09:00:00.000Z', '2026-11-12T09:05:00.000Z'
    D2, D3, D4 = '2026-11-13T09:00:00.000Z', '2026-11-14T09:00:00.000Z', '2026-11-15T09:00:00.000Z'
    D5, D6 = '2026-11-15T10:00:00.000Z', '2026-11-16T09:00:00.000Z'
    # 62 archivos: la carpeta de los 60 primeros depende de su número módulo 12 (5 por carpeta); los 2 últimos van solos
    # en una carpeta que desaparecerá. Faltan como mucho 5 a la vez: menos del 10 %, así el freno del 90 % no salta.
    carpeta_borrada = [archivo_inventado(950 + n, f'Asignatura Uno/Carpeta que se borra/Hoja {n}.pdf') for n in range(2)]
    inventario = inventario_inventado(60) + carpeta_borrada
    oculto, borrado = inventario[0], inventario[12]  # Misma carpeta: una sola llamada para los dos
    sin_listado = inventario[1]                      # Oculto al índice; el listado de su carpeta falla el 13
    recuperable, viejo = inventario[3], inventario[4]                   # Eliminados falsos de antes del arreglo
    otra_vez, en_foto = inventario[6], inventario[5]
    # Cada trozo de la ruta, codificado (como lo pide el panel desde el 14 nov, I-22)
    uri = lambda carpeta: 'file:///unidad-inventada/' + '/'.join(urllib.parse.quote(t, safe='') for t in [CARPETA_AULA_INVENTADA, *carpeta.split('/')] if t)
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = [JS_BASE_DOS_DISPOSITIVOS, js_conector_carpetas(inventario)]
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, guiones)
        conexion_b = None
        try:
            ev = lambda expresion, pestana=A: evaluar_o_nada(pestana, expresion)
            sin = lambda *quitar: [a for a in inventario if a['id'] not in {q['id'] for q in quitar}]
            poner = lambda lista, ocultos=(), pestana=A: ev(f'''Object.assign(window.__carpetas, {{ archivos: {json.dumps(lista)},
                ocultosAlIndice: {json.dumps([o['id'] for o in ocultos])}, listados: [] }}); 0''', pestana)
            foto = lambda pestana=A: ev('leerFotoCarpetas()', pestana)
            novedades = lambda pestana=A: ev('store.list("novedadesCarpetas")', pestana)
            de_tipo = lambda lista, tipo: sorted(n.get('idArchivo') for n in lista or [] if n.get('tipo') == tipo)
            listados = lambda pestana=A: ev('window.__carpetas.listados', pestana)
            revisar = lambda ahora, completa=True, pestana=A: ev(f'revisarCarpetas({{ {"completa: true, " if completa else ""}ahora: "{ahora}" }})', pestana)

            def eliminado_falso(archivo, detectada):
                """Un eliminado «de antes del arreglo»: fuera de la foto, con su novedad y su por revisar ausente."""
                return ev(f'''(async () => {{
                    const foto = await leerFotoCarpetas(); const anterior = foto[{json.dumps(archivo['id'])}];
                    delete foto[anterior.id]; await guardarFotoCarpetas(foto);
                    const {{ id, ...campos }} = crearNovedadCarpetas("eliminado", anterior, null, "{detectada}");
                    await store.update("novedadesCarpetas", id, campos);
                    await store.update("pendientesCarpetas", idPendienteCarpetas(anterior.id), {{ ...camposPendienteNuevo(anterior, "{D0}"), ausenteDesde: "{detectada}" }});
                    return true; }})()''')

            await ev(f'window.__latenciaMs = 1; window.__retrasoEventosMs = 5; guardarAjuste({{ carpetaAula: {json.dumps(CARPETA_AULA_INVENTADA)} }})')
            await A.esperar(300)
            await revisar(D0)                                             # Foto inicial, con los 62

            # Piezas puras del listado: los ids en las dos formas de texto y la página siguiente
            seguido = 'a.pdf (file, 1 bytes) file:///u/ID-UNOb.pdf (file, 2 bytes) file:///u/ID-DOSTema (folder, 0 bytes) file:///u/CARPETA-1'
            por_bloques = 'a.pdf (file, 1 bytes) file:///u/ID-UNO\nb.pdf (file, 2 bytes) file:///u/ID-DOS'
            puras = await ev(f'''[idsEnListadoDeCarpeta({json.dumps(seguido)}, ["ID-UNO", "ID-DOS", "ID-TRES"]),
                idsEnListadoDeCarpeta({json.dumps(por_bloques)}, ["ID-UNO", "ID-DOS", "ID-TRES"]),
                siguientePaginaDeListado("x\\nNote: call again with startPage=3", 2), siguientePaginaDeListado("x", 1),
                siguientePaginaDeListado("Note: there are more, use startPage", 1),
                esCarpetaNoEncontrada({{ code: "NOT_FOUND" }}), esCarpetaNoEncontrada({{ code: "upstream_error" }}),
                uriDeCarpetaDelAula({{ unidad: "u", raiz: "Aula Inventada" }}, "Asignatura Uno/Tema 1"), uriDeCarpetaDelAula({{ unidad: "u", raiz: "Aula Inventada" }}, "")]''') or []
            comprobar('Carpetas (I-22, listado): los ids salen igual del texto seguido y de un bloque por elemento; la página siguiente sale de «Note: … startPage»; solo NOT_FOUND es «no existe»; la uri es la de la carpeta, con cada trozo codificado',
                      puras == [['ID-UNO', 'ID-DOS'], ['ID-UNO', 'ID-DOS'], 3, None, 2, True, False,
                                'file:///u/Aula%20Inventada/Asignatura%20Uno/Tema%201', 'file:///u/Aula%20Inventada'], json.dumps(puras, ensure_ascii=False))

            # El lector da dónde está la carpeta del aula; el listado sigue las páginas (startPage) en las dos formas
            leida = await ev('fuentes.leerCarpetas({ desde: null })') or {}
            ubicacion = {'unidad': 'unidad-inventada', 'raiz': CARPETA_AULA_INVENTADA}
            carpeta_7, ultimo = carpeta_de(inventario[7]), inventario[19]
            en_carpeta_7 = sum(carpeta_de(a) == carpeta_7 for a in inventario)   # Una página por archivo (listadoPorPagina 1)
            paginas = []
            for forma in ('true', 'false'):
                await ev(f'Object.assign(window.__carpetas, {{ listados: [], listadoPorPagina: 1, listadoSeguido: {forma} }}); 0')
                r = await ev(f'fuentes.comprobarEnCarpeta({{ ubicacion: {json.dumps(ubicacion)}, carpeta: {json.dumps(carpeta_7)}, ids: [{json.dumps(ultimo["id"])}, "ID-QUE-NO-ESTA"] }})') or {}
                paginas.append([r, [l.get('startPage') for l in await listados() or []]])
            await ev('Object.assign(window.__carpetas, { listados: [], listadoPorPagina: null, listadoSeguido: false }); 0')
            no_existe = await ev(f'fuentes.comprobarEnCarpeta({{ ubicacion: {json.dumps(ubicacion)}, carpeta: "No existe/Tampoco", ids: ["X"] }})') or {}
            await ev('window.__carpetas.listadoFalla = true; 0')
            falla = await ev(f'fuentes.comprobarEnCarpeta({{ ubicacion: {json.dumps(ubicacion)}, carpeta: {json.dumps(carpeta_7)}, ids: ["X"] }})') or {}
            await ev('window.__carpetas.listadoFalla = null; 0')
            bien = lambda r: r.get('ok') is True and r.get('existe') is True and r.get('presentes') == [ultimo['id']]
            comprobar('Carpetas (I-22, listado): el lector dice dónde está la carpeta del aula; el listado sigue «startPage» hasta el final (texto seguido y por bloques); NOT_FOUND = no existe; otro error = ok false',
                      leida.get('ubicacion') == ubicacion and all(bien(r) and pasos == [None, *range(2, en_carpeta_7 + 1)] for r, pasos in paginas)
                      and no_existe.get('ok') is True and no_existe.get('existe') is False and falla.get('ok') is False,
                      json.dumps([leida.get('ubicacion'), paginas, no_existe, falla], ensure_ascii=False)[:600])

            # 1) Dos revisiones completas el mismo día (la de la sincronización y el botón): nada eliminado, sin listados
            await poner(sin(borrado, *carpeta_borrada), ocultos=[oculto, sin_listado])
            await revisar(D1)
            r = await revisar(D1B) or {}
            f = await foto() or {}
            faltan = [oculto, borrado, sin_listado, *carpeta_borrada]
            comprobar('Carpetas (I-22): dos revisiones completas el mismo día no dan nada por eliminado (faltaDesde de la primera) y no listan ninguna carpeta',
                      r.get('ok') is True and de_tipo(await novedades(), 'eliminado') == [] and await listados() == []
                      and all((f.get(a['id']) or {}).get('faltaDesde') == D1 for a in faltan), f'{r} {[f.get(a["id"]) for a in faltan]}')

            # 2) Al día siguiente: el oculto está en su carpeta (se queda, sin faltaDesde); el borrado no (eliminado); el
            #    listado que falla no decide; la carpeta que no existe espera también si la del aula no se puede listar
            await ev(f'window.__carpetas.listadoFalla = {json.dumps([carpeta_de(sin_listado), ""])}; 0')
            r = await revisar(D2) or {}
            f = await foto() or {}
            pedidas = [l.get('uri') for l in await listados() or []]
            eliminados = de_tipo(await novedades(), 'eliminado')
            comprobar('Carpetas (I-22): al día siguiente, el que sigue en su carpeta se queda sin faltaDesde y el borrado sale eliminado (los dos de la misma carpeta, una llamada)',
                      r.get('ok') is True and eliminados == [borrado['id']] and oculto['id'] in f and 'faltaDesde' not in f[oculto['id']]
                      and borrado['id'] not in f and pedidas.count(uri(carpeta_de(oculto))) == 1, f'{eliminados} {f.get(oculto["id"])} {pedidas}')
            comprobar('Carpetas (I-22): si el listado falla, no se decide nada (sigue con su faltaDesde); una carpeta que no existe espera si tampoco se puede listar la del aula',
                      (f.get(sin_listado['id']) or {}).get('faltaDesde') == D1 and all((f.get(a['id']) or {}).get('faltaDesde') == D1 for a in carpeta_borrada)
                      and uri('') in pedidas and uri(carpeta_de(carpeta_borrada[0])) in pedidas, f'{f.get(sin_listado["id"])} {pedidas}')
            comprobar('Carpetas (I-22): read_resource solo se pide sobre carpetas de la del aula, nunca sobre un archivo',
                      bool(pedidas) and all(p.startswith(uri('')) and not p.endswith('.pdf') for p in pedidas), str(pedidas))

            # 2b) I-24: otra revisión completa el mismo día (D2) da el mismo recuento: el oculto ya visto en su carpeta no
            #     vuelve a contar como «no ha llegado»
            primero = r.get('sinLlegar')
            repetida = await revisar('2026-11-13T09:05:00.000Z') or {}
            f = await foto() or {}
            comprobar('Carpetas (I-24): dos revisiones completas el mismo día dan el mismo recuento de «no han llegado» (lo visto en su carpeta no se cuenta otra vez)',
                      isinstance(primero, int) and repetida.get('sinLlegar') == primero and 'faltaDesde' not in f[oculto['id']]
                      and f[oculto['id']].get('vistoEnCarpeta') == D2, f'{primero} {repetida.get("sinLlegar")} {f.get(oculto["id"])}')

            # 3) Con el listado bien: la carpeta que ya no existe da sus 2 archivos por eliminados; el oculto del listado
            #    que falló está en su carpeta y se queda
            await ev('window.__carpetas.listadoFalla = null; window.__carpetas.listados = []; 0')
            r = await revisar(D3) or {}
            f = await foto() or {}
            eliminados = de_tipo(await novedades(), 'eliminado')
            comprobar('Carpetas (I-22): si la carpeta ya no existe (NOT_FOUND) y la del aula sí se puede listar, sus archivos salen eliminados; el que estaba sin decidir y sigue en su carpeta se queda',
                      eliminados == sorted([borrado['id']] + [a['id'] for a in carpeta_borrada]) and sin_listado['id'] in f
                      and 'faltaDesde' not in f[sin_listado['id']] and r.get('cuantas', {}).get('eliminado') == 2, f'{eliminados} {r}')

            # 4) Eliminados falsos de antes del arreglo: el de hace 5 días sigue en su carpeta y se recupera (foto, sin
            #    «nuevo», sin novedad, por revisar sin ausente); el de hace 40 días no se mira
            await eliminado_falso(recuperable, '2026-11-10T09:00:00.000Z')
            await eliminado_falso(viejo, '2026-10-06T09:00:00.000Z')
            await poner(sin(borrado, *carpeta_borrada), ocultos=[oculto, sin_listado, recuperable, viejo])
            r = await revisar(D4) or {}
            f = await foto() or {}
            lista = await novedades() or []
            pendiente = await ev(f'store.get("pendientesCarpetas", idPendienteCarpetas({json.dumps(recuperable["id"])}))') or {}
            pedidas = [l.get('uri') for l in await listados() or []]
            texto = await ev(f'describirRevisionCarpetas({json.dumps(r)})') or ''
            comprobar('Carpetas (I-22): un «eliminado» de los últimos 30 días que sigue en su carpeta vuelve a la foto, pierde la novedad, no sale «nuevo» y su por revisar deja de estar ausente',
                      recuperable['id'] in f and recuperable['id'] not in de_tipo(lista, 'eliminado') and recuperable['id'] not in de_tipo(lista, 'nuevo')
                      and not pendiente.get('ausenteDesde') and pendiente.get('idArchivo') == recuperable['id'] and r.get('recuperados') == 1
                      and '1 archivo que se había dado por eliminado sigue ahí.' in texto, f'{r} {pendiente} {texto}')
            comprobar('Carpetas (I-22): un «eliminado» de hace más de 30 días no se comprueba (no se lista su carpeta) y se queda como estaba',
                      viejo['id'] in de_tipo(lista, 'eliminado') and viejo['id'] not in f and uri(carpeta_de(viejo)) not in pedidas, str(pedidas))

            # 5) Un eliminado que vuelve a llegar en una lectura de entre medias (modificado) no sale «nuevo»; y una novedad
            #    «eliminado» de un archivo que ya está en la foto se quita aunque el archivo no llegue
            await ev(f'''(async () => {{ const anterior = (await leerFotoCarpetas())[{json.dumps(en_foto["id"])}];
                const {{ id, ...campos }} = crearNovedadCarpetas("eliminado", anterior, null, "{D3}"); await store.update("novedadesCarpetas", id, campos); return true; }})()''')
            vuelve = borrado | {'modificado': '2026-11-15T09:30:00Z'}
            await poner(sin(borrado, *carpeta_borrada) + [vuelve], ocultos=[oculto, sin_listado, viejo])
            r = await revisar(D5, completa=False) or {}
            f = await foto() or {}
            lista = await novedades() or []
            comprobar('Carpetas (I-22): un eliminado que vuelve en cualquier lectura (con otra fecha) sale «modificado», no «nuevo», vuelve a la foto y pierde la novedad «eliminado»',
                      r.get('completa') is False and borrado['id'] in f and borrado['id'] not in de_tipo(lista, 'nuevo')
                      and borrado['id'] in de_tipo(lista, 'modificado') and borrado['id'] not in de_tipo(lista, 'eliminado'), f'{r} {de_tipo(lista, "eliminado")}')
            comprobar('Carpetas (I-22): una novedad «eliminado» de un archivo que ya está en la foto se quita',
                      en_foto['id'] in f and en_foto['id'] not in de_tipo(lista, 'eliminado'), str(de_tipo(lista, 'eliminado')))

            # 6) Dos dispositivos revisan a la vez y recuperan el mismo archivo: queda en la foto, sin novedad «eliminado»
            #    ni «nuevo», y el «visto» que B puso en otra novedad no se pierde
            await eliminado_falso(otra_vez, '2026-11-12T09:00:00.000Z')
            todos = sin(*carpeta_borrada)
            ocultos_b = [oculto, sin_listado, viejo, otra_vez]
            await poner(todos, ocultos=ocultos_b)
            pestana_b, conexion_b = await abrir_otra_pestana(navegador_cdp, contexto, url + '#hoy', guiones)
            await esperar_panel_listo(pestana_b, url)
            await ev('window.__latenciaMs = 1; window.__retrasoEventosMs = 5; 0', pestana_b)
            await poner(todos, ocultos=ocultos_b, pestana=pestana_b)
            modificada = next((n for n in await novedades() or [] if n['idArchivo'] == borrado['id'] and n['tipo'] == 'modificado'), {})
            await ev(f'store.update("novedadesCarpetas", {json.dumps(modificada.get("id", "-"))}, {{ visto: "{D5}" }})', pestana_b)
            await A.esperar(600)
            await asyncio.gather(revisar(D6), revisar(D6, pestana=pestana_b))
            await A.esperar(800)
            en_a, en_b = await novedades() or [], await novedades(pestana_b) or []
            f_a, f_b = await foto() or {}, await foto(pestana_b) or {}
            visto = next((n for n in en_a if n.get('id') == modificada.get('id')), {})
            comprobar('Carpetas (I-22, dos dispositivos): revisando a la vez, el recuperado queda en la foto de los dos, sin «eliminado» ni «nuevo», y el «visto» de B en otra novedad se queda',
                      otra_vez['id'] in f_a and otra_vez['id'] in f_b and all(otra_vez['id'] not in de_tipo(l, 'eliminado') + de_tipo(l, 'nuevo') for l in (en_a, en_b))
                      and visto.get('visto') == D5 and len({n['id'] for n in en_a}) == len(en_a), f'{visto} {de_tipo(en_a, "eliminado")}')
            errores = [e for e in errores_canvas(A) + errores_canvas(pestana_b) if AVISO_LISTADO_FALLIDO not in str(e)]
            comprobar('Carpetas (I-22): sin errores de JavaScript (salvo el aviso, sin datos, del listado que falla a propósito)', not errores, str(errores[:3]))
        finally:
            if conexion_b:
                await conexion_b.close()
            await conexion_a.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


async def probar_carpetas_indice_que_pierde_al_azar(nav, url=URL_PANEL):
    """I-22 (todo inventado): un índice que deja fuera en cada búsqueda una parte de los archivos al azar (siempre la
    misma con la misma semilla) y otros dos siempre (como en la medida real: faltan casi siempre los mismos), durante 6 días con dos revisiones completas cada día (la de la sincronización y el
    botón). Ningún archivo está borrado: ninguno puede salir «eliminado» y la foto sigue con todos. Alguna revisión no
    vale porque, con lo perdido y lo que se corre entre páginas, llega menos del 90 % (y entonces no cambia nada)."""
    inventario = [a | {'modificado': '2026-01-15T10:00:00Z'} for a in inventario_inventado(120)]   # Fuera de la pasada de recientes
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, [JS_BASE_DOS_DISPOSITIVOS, js_conector_carpetas(inventario)])
        try:
            ev = lambda expresion: evaluar_o_nada(A, expresion)
            await ev(f'window.__latenciaMs = 1; window.__retrasoEventosMs = 5; guardarAjuste({{ carpetaAula: {json.dumps(CARPETA_AULA_INVENTADA)} }})')
            await A.esperar(300)
            await ev('revisarCarpetas({ ahora: "2026-11-10T09:00:00.000Z" })')            # Foto inicial, con todo
            await ev(f'Object.assign(window.__carpetas, {{ perderAlAzar: 0.04, semilla: 7, ocultosAlIndice: {json.dumps([inventario[5]["id"], inventario[77]["id"]])} }}); 0')
            resultados = []
            for dia in range(11, 17):
                for hora in ('09:00', '09:05'):
                    resultados.append(await ev(f'revisarCarpetas({{ completa: true, ahora: "2026-11-{dia}T{hora}:00.000Z" }})') or {})
            eliminados = [n for n in await ev('store.list("novedadesCarpetas")') or [] if n['tipo'] == 'eliminado']
            sin_llegar = sum(r.get('sinLlegar') or 0 for r in resultados)
            en_foto = len(await ev('leerFotoCarpetas()') or {})
            validas = sum(bool(r.get('ok')) for r in resultados)
            comprobar('Carpetas (I-22): con un índice que pierde archivos al azar, 12 revisiones completas en 6 días (al menos 8 valen) no dan ninguno por eliminado y la foto sigue con los 120',
                      validas >= 8 and sin_llegar > 0 and eliminados == [] and en_foto == 120,
                      f'eliminados={len(eliminados)} sinLlegar={sin_llegar} foto={en_foto} {[r.get("motivo") or r.get("sinLlegar") for r in resultados]}')
        finally:
            await conexion_a.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


async def probar_carpetas_comprobacion_visible(nav, url=URL_PANEL):
    """I-22, comprobación real del 14 nov (todo inventado): con la v33, ningún eliminado se recuperó por el listado de
    su carpeta y el panel no decía por qué. Ahora: la uri va codificada (el puente podría rechazar espacios y tildes),
    se lee el listado que llega en bloques «resource» o con la unidad escrita de otra forma, un listado ilegible no
    decide nada, y el aviso de la revisión y Estado de las fuentes dicen cuántas carpetas se han listado y cuántas no
    (con el motivo), o que falta la ubicación."""
    inventario = inventario_inventado(60)
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, [JS_BASE_DOS_DISPOSITIVOS, js_conector_carpetas(inventario)])
        try:
            ev = lambda expresion: evaluar_o_nada(A, expresion)
            modos = ('listadoRechazaSinCodificar', 'listadoComoRecurso', 'unidadEnListado', 'listadoIlegible', 'listadoFalla', 'sinUri')
            def poner(ocultos=(), **modo):
                valores = {m: modo.get(m, None) for m in modos}
                return ev(f'''Object.assign(window.__carpetas, {{ archivos: {json.dumps(inventario)}, ocultosAlIndice: {json.dumps([o['id'] for o in ocultos])},
                    listados: [] }}, {json.dumps(valores)}); 0''')
            dia = iter(range(12, 30))
            revisar = lambda: ev(f'revisarCarpetas({{ completa: true, ahora: "2026-11-{next(dia)}T09:00:00.000Z" }})')
            texto_de = lambda r: ev(f'describirRevisionCarpetas({json.dumps(r)})')
            foto = lambda: ev('leerFotoCarpetas()')
            eliminados = lambda: ev('store.list("novedadesCarpetas").then(l => l.filter(n => n.tipo === "eliminado").map(n => n.idArchivo).sort())')

            def eliminado_falso(archivo):
                """Un eliminado «de antes del arreglo»: fuera de la foto y con su novedad «eliminado» (hace 1 día)."""
                return ev(f'''(async () => {{
                    const foto = await leerFotoCarpetas(); const anterior = foto[{json.dumps(archivo['id'])}];
                    delete foto[anterior.id]; await guardarFotoCarpetas(foto);
                    const {{ id, ...campos }} = crearNovedadCarpetas("eliminado", anterior, null, "2026-11-11T20:00:00.000Z");
                    await store.update("novedadesCarpetas", id, campos); return true; }})()''')

            await ev(f'window.__latenciaMs = 1; window.__retrasoEventosMs = 5; guardarAjuste({{ carpetaAula: {json.dumps(CARPETA_AULA_INVENTADA)} }})')
            await A.esperar(300)
            await ev('revisarCarpetas({ ahora: "2026-11-11T09:00:00.000Z" })')        # Foto inicial

            # 1) El puente rechaza la uri con espacios sin codificar: el panel la manda codificada y recupera el eliminado
            a = inventario[3]
            await eliminado_falso(a)
            await poner(ocultos=[a], listadoRechazaSinCodificar=True)
            r = await revisar() or {}
            pedidas = [l.get('uri') for l in await ev('window.__carpetas.listados') or []]
            texto = await texto_de(r) or ''
            comprobar('Carpetas (I-22, v33): la uri del listado va codificada (sin espacios), y el eliminado que sigue en su carpeta se recupera; el aviso dice «siguen ahí» y cuántas carpetas se han comprobado',
                      a['id'] in (await foto() or {}) and a['id'] not in (await eliminados() or []) and bool(pedidas)
                      and all(' ' not in p and '%20' in p for p in pedidas) and r.get('comprobacion') == 'Comprobadas 1 carpeta: 5 elementos leídos; encontrados 1 de 1.'
                      and texto.endswith('1 archivo que se había dado por eliminado sigue ahí. Comprobadas 1 carpeta: 5 elementos leídos; encontrados 1 de 1.'), f'{pedidas} {texto}')

            # 2) y 3) El listado llega en bloques «resource» o con la unidad escrita de otra forma: se lee igual
            leidos = []
            for archivo, modo in ((inventario[4], {'listadoComoRecurso': True}), (inventario[6], {'unidadEnListado': 'b!otra-forma-de-la-unidad'})):
                await eliminado_falso(archivo)
                await poner(ocultos=[archivo], **modo)
                r = await revisar() or {}
                leidos.append([archivo['id'] in (await foto() or {}) and archivo['id'] not in (await eliminados() or []), r.get('recuperados'), r.get('comprobacion')])
            comprobar('Carpetas (I-22, v33): un listado en bloques «resource» y uno con la unidad escrita de otra forma se leen igual: se recuperan los dos',
                      leidos == [[True, 1, 'Comprobadas 1 carpeta: 5 elementos leídos; encontrados 1 de 1.'], [True, 1, 'Comprobadas 1 carpeta: 5 elementos leídos; encontrados 1 de 1.']], str(leidos))

            # 4) Dos carpetas que no se pueden listar: no se decide nada y el aviso y Estado de las fuentes lo dicen en
            #    naranja, con el motivo y el código
            d, e = inventario[7], inventario[8]
            await eliminado_falso(d)
            await eliminado_falso(e)
            await poner(ocultos=[d, e], listadoFalla=True)
            r = await revisar() or {}
            esperado = ('Comprobadas 2 carpetas: 0 elementos leídos; encontrados 0 de 2; 2 no se han podido listar: Microsoft 365 no responde ahora mismo. '
                        'Vuelve a probar en un momento (código upstream_error).')
            texto = await texto_de(r) or ''
            await ev('location.hash = "#estudios/fuentes"; 0')
            await esperar_hasta(A, f'!!{js_tarjeta("estado-fuentes")}', 5000)
            await A.esperar(500)
            linea = await ev('(p => p ? { clase: p.className, texto: p.textContent.trim() } : null)(document.getElementById("comprobacion-carpetas-fuentes"))') or {}
            comprobar('Carpetas (I-22, v33): si no se pueden listar, no se decide nada, y el aviso y Estado de las fuentes (en naranja) dicen cuántas carpetas, cuántas fallaron, el motivo y el código',
                      sorted([d['id'], e['id']]) == [i for i in await eliminados() or [] if i in (d['id'], e['id'])]
                      and r.get('comprobacion') == esperado and texto.endswith(esperado)
                      and linea.get('clase') == 'estado-carpetas-aviso' and linea.get('texto') == f'Carpetas, comprobación: {esperado}', f'{r.get("comprobacion")} {linea}')
            await poner()                                                       # Vuelven a llegar: se recuperan por la búsqueda
            r = await revisar() or {}
            await A.esperar(500)
            linea = await ev('(p => p ? { clase: p.className, texto: p.textContent.trim() } : null)(document.getElementById("comprobacion-carpetas-fuentes"))') or {}
            comprobar('Carpetas (I-22, v33): los que vuelven por la búsqueda se recuperan («siguen ahí»), y sin nada que comprobar la línea de Estado de las fuentes se queda con la última comprobación',
                      r.get('recuperados') == 2 and r.get('comprobacion') is None and 'siguen ahí.' in (await texto_de(r) or '')
                      and linea.get('texto') == f'Carpetas, comprobación: {esperado}', f'{r} {linea}')

            # 5) Un listado ilegible no da por eliminado un archivo de la foto que falta desde otro día
            g = inventario[9]
            await poner(ocultos=[g])
            await revisar()                                                     # Falta por primera vez
            await poner(ocultos=[g], listadoIlegible=True)
            r = await revisar() or {}
            en_foto = (await foto() or {}).get(g['id']) or {}
            comprobar('Carpetas (I-22, v33): un listado sin ningún elemento reconocible no decide nada (el archivo sigue en la foto, sin eliminar) y lo dice',
                      bool(en_foto.get('faltaDesde')) and g['id'] not in (await eliminados() or [])
                      and 'no se ha podido listar: El listado de la carpeta no trae ningún elemento reconocible.' in (r.get('comprobacion') or ''), f'{en_foto} {r.get("comprobacion")}')

            # 6) Sin la ubicación de la carpeta del aula (la búsqueda sin uri): lo dice
            h = inventario[10]
            await eliminado_falso(h)
            await poner(ocultos=[h], sinUri=True)
            r = await revisar() or {}
            comprobar('Carpetas (I-22, v33): si no se sabe dónde está la carpeta del aula, el aviso dice cuántos archivos no se han podido comprobar y por qué',
                      r.get('comprobacion') == 'No se ha podido comprobar 1 archivo en su carpeta: no se sabe dónde está la carpeta del aula.'
                      and await ev('window.__carpetas.listados.length') == 0, str(r.get('comprobacion')))
            errores = [x for x in errores_canvas(A) if AVISO_LISTADO_FALLIDO not in str(x)]
            comprobar('Carpetas (I-22, v33): sin errores de JavaScript (salvo el aviso, sin datos, del listado que falla a propósito)', not errores, str(errores[:3]))
        finally:
            await conexion_a.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


async def probar_carpetas_listado_entero(nav, url=URL_PANEL):
    """I-22, comprobación real de la v34 (todo inventado): el panel listó 11 carpetas sin errores y no encontró ningún
    id. Causa probable: el puente pone en payload solo el primer bloque y el panel leía solo el payload. Ahora: se lee el
    resultado entero; un elemento es «(file|folder, …) file:///…» (la uri pedida repetida no cuenta); la línea dice
    cuántos elementos ha leído y cuántos encontrados de cuántos; un listado al que le falta un archivo que SÍ ha llegado
    en la búsqueda (un testigo) no decide nada; un NOT_FOUND de una carpeta con testigos es falso; y en una carpeta sin
    testigos el listado recupera pero nunca elimina."""
    # Una carpeta con un solo archivo y una subcarpeta: su listado trae un elemento (la subcarpeta), pero ningún testigo
    solo = archivo_inventado(970, 'Asignatura Uno/Carpeta de uno/Solo.pdf')
    inventario = inventario_inventado(60) + [solo, archivo_inventado(971, 'Asignatura Uno/Carpeta de uno/Dentro/Otro.pdf')]
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, [JS_BASE_DOS_DISPOSITIVOS, js_conector_carpetas(inventario)])
        try:
            ev = lambda expresion: evaluar_o_nada(A, expresion)
            modos = ('listadoPayloadPrimerBloque', 'listadoRepiteUri', 'listadoIlegible', 'listadoSinIds', 'carpetasNoEncontradas')
            def poner(ocultos=(), **modo):
                valores = {m: modo.get(m, None) for m in modos}
                return ev(f'''Object.assign(window.__carpetas, {{ archivos: {json.dumps(inventario)}, ocultosAlIndice: {json.dumps([o['id'] for o in ocultos])},
                    listados: [] }}, {json.dumps(valores)}); 0''')
            dia = iter(range(12, 30))
            revisar = lambda: ev(f'revisarCarpetas({{ completa: true, ahora: "2026-11-{next(dia)}T09:00:00.000Z" }})')
            foto = lambda: ev('leerFotoCarpetas()')
            eliminados = lambda: ev('store.list("novedadesCarpetas").then(l => l.filter(n => n.tipo === "eliminado").map(n => n.idArchivo).sort())')

            def eliminado_falso(archivo):
                """Un eliminado «de antes del arreglo»: fuera de la foto y con su novedad «eliminado»."""
                return ev(f'''(async () => {{
                    const foto = await leerFotoCarpetas(); const anterior = foto[{json.dumps(archivo['id'])}];
                    delete foto[anterior.id]; await guardarFotoCarpetas(foto);
                    const {{ id, ...campos }} = crearNovedadCarpetas("eliminado", anterior, null, "2026-11-11T20:00:00.000Z");
                    await store.update("novedadesCarpetas", id, campos); return true; }})()''')

            # Leer el resultado entero: todos los bloques, y el payload solo si no está ya dentro (búsqueda y Excel, igual)
            casos = [
                {'payload': 'A\nB', 'content': [{'type': 'text', 'text': 'A'}, {'type': 'text', 'text': 'B'}]},   # Como la búsqueda: igual que antes
                {'payload': 'TODO', 'content': [{'type': 'text', 'text': 'TODO'}]},                                 # Como el Excel: igual que antes
                {'payload': 'A', 'content': [{'type': 'text', 'text': 'A'}, {'type': 'text', 'text': 'B'}]},       # Payload = solo el primer bloque
                {'payload': 'X', 'content': [{'type': 'text', 'text': 'A'}]},                                      # Distintos: los dos
                {'content': [{'type': 'resource', 'resource': {'text': 'R'}}]}]
            textos = await ev(f'{json.dumps(casos)}.map(textoDeResultadoConector)') or []
            elementos = await ev('''[contarElementosDeListado("Contents of file:///u/Aula/Tema:"),
                contarElementosDeListado("a.pdf (file, 1 bytes) file:///u/ID-1b.pdf (file, 2 bytes) file:///u/ID-2Tema (folder, 0 bytes) file:///u/C-1")]''') or []
            comprobar('Carpetas (I-22, v34): el resultado se lee entero (todos los bloques; el payload solo si no está dentro), la búsqueda y el Excel salen igual, y la uri pedida repetida no cuenta como elemento',
                      textos == ['A\nB', 'TODO', 'A\nB', 'A\nX', 'R'] and elementos == [0, 3], json.dumps([textos, elementos]))

            await ev(f'window.__latenciaMs = 1; window.__retrasoEventosMs = 5; guardarAjuste({{ carpetaAula: {json.dumps(CARPETA_AULA_INVENTADA)} }})')
            await A.esperar(300)
            await ev('revisarCarpetas({ ahora: "2026-11-11T09:00:00.000Z" })')        # Foto inicial

            # 1) El puente pone en payload solo el primer bloque (un elemento por bloque, la uri repetida delante): se
            #    lee entero y el eliminado que no es el primero de su carpeta se recupera; la línea cuenta lo leído
            a = inventario[15]                                      # Su carpeta: 3, 15, 27, 39 y 51 (el 3 va primero)
            await eliminado_falso(a)
            await poner(ocultos=[a], listadoPayloadPrimerBloque=True, listadoRepiteUri=True)
            r = await revisar() or {}
            comprobar('Carpetas (I-22, v34): con el payload de un solo bloque, el listado se lee entero: se recupera el eliminado y la línea dice elementos leídos y encontrados X de Y',
                      a['id'] in (await foto() or {}) and a['id'] not in (await eliminados() or [])
                      and r.get('comprobacion') == 'Comprobadas 1 carpeta: 5 elementos leídos; encontrados 1 de 1.', str(r.get('comprobacion')))

            # 2) Un listado al que le falta un archivo que ha llegado en la búsqueda (un testigo) no decide: el que falta
            #    desde ayer sigue en la foto
            g, testigo = inventario[9], inventario[21]               # Misma carpeta
            await poner(ocultos=[g])
            await revisar()                                          # Falta por primera vez
            await poner(ocultos=[g], listadoSinIds=[g['id'], testigo['id']])
            r = await revisar() or {}
            en_foto = (await foto() or {}).get(g['id']) or {}
            comprobar('Carpetas (I-22, v34): un listado al que le falta un testigo (un archivo de la carpeta que sí ha llegado) no decide nada y lo dice',
                      bool(en_foto.get('faltaDesde')) and g['id'] not in (await eliminados() or [])
                      and r.get('comprobacion') == 'Comprobadas 1 carpeta: 3 elementos leídos; encontrados 0 de 1; 1 no se ha podido listar: El listado no trae todo lo que hay en la carpeta.',
                      f'{en_foto} {r.get("comprobacion")}')

            # 3) NOT_FOUND de una carpeta de la que la búsqueda acaba de traer archivos: es falso y no elimina
            await poner(ocultos=[g], carpetasNoEncontradas=[carpeta_de(g)])
            r = await revisar() or {}
            comprobar('Carpetas (I-22, v34): un NOT_FOUND de una carpeta con testigos es falso: no elimina nada y lo dice',
                      g['id'] in (await foto() or {}) and g['id'] not in (await eliminados() or [])
                      and 'La carpeta dice no existir, pero la búsqueda acaba de traer archivos de ella' in (r.get('comprobacion') or ''), str(r.get('comprobacion')))
            await poner()
            await revisar()                                          # g vuelve: pierde faltaDesde

            # 4) Carpeta sin testigos (su único archivo es el que falta): un listado que no lo trae no elimina
            await poner(ocultos=[solo])
            await revisar()                                          # Falta por primera vez
            await poner(ocultos=[solo], listadoSinIds=[solo['id']])
            r = await revisar() or {}
            comprobar('Carpetas (I-22, v34): en una carpeta sin testigos, un listado que no trae el archivo no lo elimina: «1 sin comprobar: carpeta sin archivos de referencia»',
                      solo['id'] in (await foto() or {}) and solo['id'] not in (await eliminados() or [])
                      and r.get('comprobacion') == 'Comprobadas 1 carpeta: 1 elemento leído; encontrados 0 de 1; 1 sin comprobar: carpeta sin archivos de referencia.'
                      and r.get('ok') is True, str(r.get('comprobacion')))
            # ... pero sí lo recupera si lo trae (un eliminado de esa carpeta)
            await poner()
            await revisar()
            await eliminado_falso(solo)
            await poner(ocultos=[solo])
            r = await revisar() or {}
            comprobar('Carpetas (I-22, v34): en una carpeta sin testigos, el listado sí recupera un eliminado que sigue ahí',
                      solo['id'] in (await foto() or {}) and solo['id'] not in (await eliminados() or []) and r.get('recuperados') == 1, str(r))

            # 5) Un listado ilegible aunque repita la uri pedida (con «file:///») no cuenta como bueno
            await poner(ocultos=[g])
            await revisar()
            await poner(ocultos=[g], listadoIlegible=True, listadoRepiteUri=True)
            r = await revisar() or {}
            comprobar('Carpetas (I-22, v34): una respuesta que solo repite la uri pedida no es un listado: no decide nada',
                      g['id'] in (await foto() or {}) and g['id'] not in (await eliminados() or [])
                      and 'El listado de la carpeta no trae ningún elemento reconocible' in (r.get('comprobacion') or ''), str(r.get('comprobacion')))
            errores = [x for x in errores_canvas(A) if AVISO_LISTADO_FALLIDO not in str(x)]
            comprobar('Carpetas (I-22, v34): sin errores de JavaScript (salvo el aviso, sin datos, del listado que falla a propósito)', not errores, str(errores[:3]))
        finally:
            await conexion_a.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


async def probar_interfaz_carpetas(nav, url=URL_PANEL, fecha_simulada=None):
    """Etapa 6d, parte 3: tarjeta «Novedades en las carpetas», «Sincronizar ahora» con «Revisando carpetas…», Estado de
    las fuentes, el campo de Ajustes, dos dispositivos, la limpieza de las vistas y el móvil. Todo inventado."""
    # Agrupar «carpeta renombrada o movida»: con 2 archivos no se agrupa, con 3 sí
    movido = lambda n, de, a: {'id': f'mov-{n}', 'tipo': 'movido', 'idArchivo': f'A{n}', 'nombre': f'f{n}.pdf', 'ruta': f'{a}/f{n}.pdf',
                               'rutaAnterior': f'{de}/f{n}.pdf', 'asignatura': a.split('/')[0], 'modificado': '2026-11-03T10:00:00Z', 'detectadaEl': '2026-11-03T11:00:00Z'}
    dos = [movido(n, 'Asignatura Uno/Tema viejo', 'Asignatura Uno/Tema nuevo') for n in range(2)]
    tres = [movido(n, 'Asignatura Uno/Tema viejo', 'Asignatura Uno/Tema nuevo') for n in range(3)]
    con_dos = await evaluar_o_nada(nav, f'agruparCarpetasMovidas({json.dumps(dos)})') or []
    con_tres = await evaluar_o_nada(nav, f'agruparCarpetasMovidas({json.dumps(tres)})') or []
    comprobar('Carpetas (tarjeta): 3 archivos con el mismo cambio de carpeta son una línea «carpeta» (con 2, no se agrupan)',
              len(con_dos) == 2 and all(l['tipo'] == 'movido' for l in con_dos) and len(con_tres) == 1
              and con_tres[0].get('tipo') == 'carpeta' and con_tres[0].get('de') == 'Asignatura Uno/Tema viejo'
              and con_tres[0].get('a') == 'Asignatura Uno/Tema nuevo' and con_tres[0].get('archivos') == 3, json.dumps([con_dos, con_tres])[:300])

    base_google = js_conector_google()
    # Fecha muy antigua: desde I-19, la foto inicial deja por revisar lo modificado en los últimos 7 días, y esta prueba
    # no debe depender del día en que se ejecuta (con --fecha 2026-11-08, el 1 nov caía dentro)
    inventario = [archivo | {'modificado': '2025-01-01T10:00:00Z'} for archivo in inventario_inventado(60)]
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [JS_BASE_DOS_DISPOSITIVOS, base_google, js_conector_carpetas(inventario)]
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, guiones)
        conexion_b = None
        try:
            ev = lambda expresion, pestana=A: evaluar_o_nada(pestana, expresion)
            tarjeta = lambda pestana=A: estado_tarjeta(pestana, 'novedades-carpetas')
            await ev('window.__latenciaMs = 1; window.__retrasoEventosMs = 5; location.hash = "#estudios/fuentes"; 0')
            await esperar_hasta(A, '!!document.querySelector("#texto-estado-carpetas")', 5000)
            await A.esperar(300)

            # Sin nombre de carpeta: la tarjeta (cerrada) lo dice en su cabecera, y Estado de las fuentes también
            t = await tarjeta()
            estado_texto = await ev('document.querySelector("#texto-estado-carpetas")?.textContent || ""')
            comprobar('Carpetas (tarjeta): en Estudios, cerrada por defecto, y sin nombre de carpeta su cabecera dice «Escribe el nombre de la carpeta del aula en Ajustes»',
                      t.get('expandida') == 'false' and 'Escribe el nombre de la carpeta del aula en Ajustes' in t.get('cabecera', '')
                      and estado_texto == 'Escribe el nombre de la carpeta del aula en Ajustes.', f'{t.get("cabecera")} | {estado_texto}')

            # El campo de Ajustes: se guarda campo a campo y no se pierde al guardar otro ajuste (I-07)
            await ev('location.hash = "#ajustes/fuentes"')
            await A.esperar(700)
            await ev(f'(c => {{ c.value = {json.dumps(CARPETA_AULA_INVENTADA)}; }})(document.querySelector(\'#form-enlaces [name="carpetaAula"]\'))')
            await ev('window.__cambios = []; window.__guardarReal = guardarAjuste; guardarAjuste = (c) => { window.__cambios.push(c); return window.__guardarReal(c); }; document.querySelector("#form-enlaces").requestSubmit(); 0')
            await A.esperar(700)
            primero = await ev('window.__cambios')
            await ev('window.__cambios = []; (c => { c.value = "Calendario inventado"; })(document.querySelector(\'#form-enlaces [name="calendarioCanvas"]\')); document.querySelector("#form-enlaces").requestSubmit(); 0')
            await A.esperar(700)
            segundo = await ev('window.__cambios')
            await ev('guardarAjuste = window.__guardarReal; guardarAjuste({ nombreAlumnoExcel: "Usuario Inventado" })')
            await A.esperar(400)
            etiqueta = await ev('document.querySelector(\'label[for="carpeta-aula"]\')?.textContent.trim()')
            comprobar('Carpetas (Ajustes): campo «Carpeta del aula» guardado campo a campo; guardar otros ajustes no lo pierde (I-07)',
                      etiqueta == 'Carpeta del aula' and primero == [{'carpetaAula': CARPETA_AULA_INVENTADA}] and segundo == [{'calendarioCanvas': 'Calendario inventado'}]
                      and await ev('leerAjustes().then(a => a.carpetaAula)') == CARPETA_AULA_INVENTADA, f'{etiqueta} {primero} {segundo}')
            await ev('guardarAjuste({ nombreAlumnoExcel: null, calendarioCanvas: null }).then(() => { location.hash = "#estudios/fuentes"; })')
            await A.esperar(700)

            # «Sincronizar ahora» la primera vez: fase «Revisando carpetas…», foto inicial y aviso con «Carpetas: …»
            await ev(JS_RELOJ_SIMULADO_BARRA)
            await ev('window.__google.pausa = null; document.querySelector("#notificacion-texto").textContent = ""; document.querySelector("#boton-sincronizar").click(); 0')
            await esperar_hasta(A, 'document.querySelector("#notificacion-texto").textContent !== ""', 10000)
            aviso = await ev('document.querySelector("#notificacion-texto").textContent') or ''
            await A.esperar(500)
            t = await tarjeta()
            comprobar('Carpetas (sincronizar): «Sincronizar ahora» revisa también las carpetas y el aviso termina con «Carpetas: …» (tras Excel y Canvas)',
                      'Carpetas: primera revisión hecha' in aviso and aviso.index('Canvas:') < aviso.index('Carpetas:'), aviso)
            comprobar('Carpetas (tarjeta): la primera vez solo hace la foto y lo dice («Foto inicial hecha el … Las novedades saldrán a partir de ahora»)',
                      'Foto inicial hecha el' in (t.get('visible', '') + await ev('document.querySelector("#carpetas-foto-inicial")?.textContent || ""'))
                      and await ev('store.list("novedadesCarpetas").then(l => l.length)') == 0, t.get('visible'))

            # Novedades: nuevo, modificado, renombrado, 3 movidos con la misma carpeta y 2 movidos de otra
            await ev('''(() => { const ahora = new Date().toISOString(), c = window.__carpetas.archivos;
                c.push({ id: "ID-NUEVO-T", ruta: "Asignatura Tres/Bloque 1/Unidad 1/Nuevo inventado.pdf", modificado: ahora });
                c[1].modificado = ahora;
                c[4].ruta = c[4].ruta.replace("Apuntes 004", "Apuntes cuatro"); c[4].modificado = ahora;
                // 13, 25 y 37 están en la misma carpeta (Asignatura Dos/Bloque 2/Unidad 2), que se renombra; 7 y 19, en otra, que se mueve
                for (const n of [13, 25, 37]) { c[n].ruta = "Asignatura Dos/Bloque 2/Unidad renombrada/" + c[n].ruta.split("/").pop(); c[n].modificado = ahora; }
                for (const n of [7, 19]) { c[n].ruta = "Asignatura Dos/Otra/" + c[n].ruta.split("/").pop(); c[n].modificado = ahora; }
                return 0; })()''')
            await ev('document.querySelector("#notificacion-texto").textContent = ""; document.querySelector("#boton-sincronizar").click(); 0')
            await esperar_hasta(A, 'document.querySelector("#notificacion-texto").textContent !== ""', 10000)
            await A.esperar(600)
            t = await tarjeta()
            info = await evaluar_o_nada(A, f'({js_tarjeta("novedades-carpetas")}?.querySelector(".tarjeta-cabecera .info-plegada")?.innerText || "").trim()')
            comprobar('Carpetas (tarjeta): con novedades sin ver, cerrada lo dice en azul en su cabecera («Hay novedades sin ver», M-07) y da el número',
                      t.get('expandida') == 'false' and info == 'Hay novedades sin ver' and re.search(r'Novedades en las carpetas \d+', t.get('cabecera', '')), t.get('cabecera'))
            await ev(f'{js_tarjeta("novedades-carpetas")}?.querySelector(".boton-plegar")?.click()')
            await ev(f'(t => t && t.classList.contains("tarjeta-plegada") && t.querySelector(".boton-plegar").click())({js_tarjeta("por-revisar-carpetas")}); 0')
            await ev(JS_ABRIR_GRUPOS_CARPETAS)
            await ev(JS_ABRIR_DETALLES_CARPETAS)   # Desde M-07 (paso 4), la ruta y las fechas van en «Detalles»
            await A.esperar(300)
            # Desde I-19, el archivo nuevo va en «Por revisar» y su «nuevo» no se repite en las novedades. Desde M-07,
            # «Por revisar» es otra tarjeta y las novedades van por categorías y en grupos por carpeta principal
            contenido = await ev('''(t => t ? { categorias: [...t.querySelectorAll("h3")].map(h => h.textContent),
                grupos: [...t.querySelectorAll("details.grupo-carpetas > summary")].map(s => s.textContent.trim()),
                lineas: [...t.querySelectorAll(".novedad-carpetas")].map(l => l.innerText.replace(/\\s+/g, " ").trim()),
                enlaces: t.querySelectorAll(".lista-novedades-carpetas a").length } : null)(document.querySelector('[data-plegable="novedades-carpetas"]'))''') or {}
            por_revisar = await ev('''(t => t ? [t.querySelector(".tarjeta-cabecera").innerText.replace(/\\s+/g, " ").trim(),
                ...[...t.querySelectorAll(".pendiente-carpetas")].map(l => l.innerText.replace(/\\s+/g, " ").trim())] : [])
                (document.querySelector('[data-plegable="por-revisar-carpetas"]'))''') or []
            lineas = contenido.get('lineas') or []
            texto = ' | '.join(lineas)
            comprobar('Carpetas (tarjeta): por categorías («Modificados (5)») y en un grupo por asignatura (primera carpeta de la ruta), sin enlaces; '
                      'el archivo nuevo va en la tarjeta «Por revisar» (1)',
                      contenido.get('categorias') == ['Modificados (5)'] and contenido.get('grupos') == ['Asignatura Dos (5)'] and contenido.get('enlaces') == 0
                      and len(por_revisar) == 2 and por_revisar[0] == 'Por revisar 1'
                      and por_revisar[1].startswith('Bloque 1/Unidad 1 · Nuevo inventado.pdf ') and 'Detectado el ' in por_revisar[1]
                      and 'Asignatura Tres/Bloque 1/Unidad 1/Nuevo inventado.pdf' in por_revisar[1],
                      json.dumps([contenido, por_revisar], ensure_ascii=False)[:500])
            comprobar('Carpetas (tarjeta): cada línea con tipo, subcarpeta y nombre, y en «Detalles» la ruta relativa y la fecha en hora de Madrid; '
                      'el renombrado dice el nombre anterior',
                      not any(l.startswith('nuevo ') for l in lineas)
                      and any(l.startswith('modificado Bloque 2/Unidad 2 · Apuntes 001.pdf') and ' a las ' in l and 'Asignatura Dos/' in l for l in lineas)
                      and any(l.startswith('renombrado Bloque 1/Unidad 1 · Apuntes cuatro.pdf') and 'Antes «Apuntes 004.pdf»' in l for l in lineas), texto[:500])
            comprobar('Carpetas (tarjeta): 3 archivos de la misma carpeta renombrada son una línea «Carpeta renombrada o movida: X → Y (3 archivos)» '
                      '(sin la carpeta principal, M-07; entera en «Detalles»); 2, no',
                      sum('Carpeta renombrada o movida: Bloque 2/Unidad 2 → Bloque 2/Unidad renombrada (3 archivos)' in l
                          and 'Antes en Asignatura Dos/Bloque 2/Unidad 2' in l for l in lineas) == 1
                      and sum(l.startswith('movido') and 'Antes en ' in l and 'Asignatura Dos/Otra/' in l for l in lineas) == 2, texto[:600])

            # «Revisión completa» (botón): ve lo eliminado, con la barra y los botones desactivados mientras dura
            # Desde el 11 nov, un archivo sale eliminado si falta en dos revisiones completas seguidas: la primera, un minuto
            # antes (sin botón); la segunda, la del botón
            await ev('window.__carpetas.archivos = window.__carpetas.archivos.filter(a => a.id !== "ID-ARCHIVO-0030"); '
                     'revisarCarpetas({ completa: true, ahora: new Date(Date.parse(obtenerMomentoActual()) - 60000).toISOString() })')
            await ev(JS_FALTA_DESDE_AYER)   # I-22: la primera falta tiene que ser de otro día
            await ev('window.__carpetas.pausa = true; 0')
            await ev('document.querySelector("#notificacion-texto").textContent = ""; document.querySelector(\'[data-accion="revision-completa-carpetas"]\')?.click(); 0')
            await esperar_hasta(A, 'document.querySelector("#barra-sincronizacion-texto")?.textContent === "Revisando carpetas…"', 5000)
            en_curso = await ev('({ texto: document.querySelector("#barra-sincronizacion-texto")?.textContent, boton: document.querySelector(\'[data-accion="revision-completa-carpetas"]\')?.disabled, sincronizar: document.querySelector("#boton-sincronizar").disabled })')
            await esperar_hasta(A, 'document.querySelector("#notificacion-texto").textContent !== ""', 10000)
            await A.esperar(600)
            await ev(JS_ABRIR_GRUPOS_CARPETAS)   # «Eliminados» es una categoría nueva: su grupo empieza plegado
            await ev(JS_ABRIR_DETALLES_CARPETAS)
            await A.esperar(200)
            eliminado = await ev('[...document.querySelectorAll(".novedad-carpetas")].map(l => l.innerText.replace(/\\s+/g, " ")).find(l => l.startsWith("eliminado")) || ""')
            comprobar('Carpetas (tarjeta): «Revisión completa» lee todo con la barra («Revisando carpetas…», botones desactivados) y enseña lo eliminado',
                      (en_curso or {}).get('texto') == 'Revisando carpetas…' and (en_curso or {}).get('boton') is True and (en_curso or {}).get('sincronizar') is True
                      and 'Apuntes 030.pdf' in eliminado and 'Ya no estaba el' in eliminado, f'{en_curso} {eliminado}')

            # K: junto a «Revisión completa», su ayuda (y el botón la anuncia con aria-describedby)
            ayuda = await ev('''(b => b ? { describe: b.getAttribute("aria-describedby"), texto: document.getElementById(b.getAttribute("aria-describedby") || "-")?.textContent || "" } : null)
                (document.querySelector('[data-accion="revision-completa-carpetas"]'))''') or {}
            comprobar('Carpetas (K): junto a «Revisión completa» sale «Lee todas las carpetas y detecta archivos renombrados, movidos o eliminados. Se hace sola una vez al día.»',
                      ayuda.get('describe') == 'ayuda-revision-completa'
                      and ayuda.get('texto') == 'Lee todas las carpetas y detecta archivos renombrados, movidos o eliminados. Se hace sola una vez al día.', str(ayuda))

            # J: «Revisión completa» con la tarjeta abierta no mueve la página y el foco vuelve al botón, bien y con fallo
            for caso, preparar_caso in (('bien', ''), ('con fallo', 'window.__carpetas.fallarPagina = 0; window.__carpetas.codigoFallo = "upstream_error";')):
                # Se cierra el aviso anterior antes de medir: su hueco inferior (--alto-notificacion) cambia el alto de la página
                await ev('''cerrarNotificacion(); document.querySelector('[data-accion="revision-completa-carpetas"]').scrollIntoView({ block: "center" }); 0''')
                await A.esperar(300)
                antes = await ev('Math.round(scrollY)')
                await ev(preparar_caso + '''window.__carpetas.pausa = true; document.querySelector("#notificacion-texto").textContent = "";
                    (b => { b.focus(); b.click(); })(document.querySelector('[data-accion="revision-completa-carpetas"]')); 0''')
                await esperar_hasta(A, 'document.querySelector("#barra-sincronizacion-texto")?.textContent === "Revisando carpetas…"', 5000)
                durante = await ev('Math.round(scrollY)')
                await esperar_hasta(A, 'document.querySelector("#notificacion-texto").textContent !== ""', 10000)
                await A.esperar(600)
                despues = await ev('''({ y: Math.round(scrollY), foco: document.activeElement?.dataset?.claveFoco || document.activeElement?.tagName,
                    abierta: document.querySelector('[data-plegable="novedades-carpetas"] .boton-plegar')?.getAttribute("aria-expanded") })''') or {}
                comprobar(f'Carpetas (J): «Revisión completa» ({caso}) con la tarjeta abierta no mueve la página (al pulsar, mientras lee y al terminar) y el foco vuelve al botón',
                          bool(antes) and antes > 0 and durante == antes and despues.get('y') == antes and despues.get('foco') == 'revision-completa-carpetas'
                          and despues.get('abierta') == 'true', f'{antes} {durante} {despues}')
            await ev('window.__carpetas.fallarPagina = null; window.__carpetas.codigoFallo = null; document.querySelector("#barra-sincronizacion-cerrar")?.click(); 0')

            # sinRuta: línea naranja en la cabecera
            await ev('window.__carpetas.archivos.push({ id: "ID-DOC", ruta: "x", modificado: new Date().toISOString(), webUrl: "https://ejemplo.test/_layouts/15/Doc.aspx?sourcedoc=%7Binventado%7D" }); 0')
            await ev('document.querySelector("#notificacion-texto").textContent = ""; document.querySelector("#boton-sincronizar").click(); 0')
            await esperar_hasta(A, 'document.querySelector("#notificacion-texto").textContent !== ""', 10000)
            await A.esperar(600)
            sin_ruta = await ev('''(e => e && e.getClientRects().length > 0 ? { texto: e.textContent.trim(), icono: !!e.querySelector("svg"),
                naranja: getComputedStyle(e).color === (i => (i.style.color = "var(--naranja-texto)", getComputedStyle(i).color))(document.body.appendChild(document.createElement("i"))) } : null)
                (document.querySelector('[data-plegable="novedades-carpetas"] .tarjeta-cabecera #carpetas-sin-ruta'))''')
            comprobar('Carpetas (tarjeta): si hay archivos sin carpeta, su cabecera dice en naranja «N archivos no se han podido situar en una carpeta»',
                      bool(sin_ruta) and sin_ruta['texto'] == '1 archivo no se ha podido situar en una carpeta' and sin_ruta['icono'] and sin_ruta['naranja'], str(sin_ruta))

            # Fase de la barra con fallo: «Falló: carpetas», y el motivo en Estado de las fuentes y en el aviso
            await ev('window.__carpetas.fallarPagina = 0; window.__carpetas.codigoFallo = "needs_reauth"; document.querySelector("#notificacion-texto").textContent = ""; document.querySelector("#boton-sincronizar").click(); 0')
            await esperar_hasta(A, 'document.querySelector("#notificacion-texto").textContent !== ""', 10000)
            await A.esperar(600)
            b = await ev(JS_ESTADO_BARRA) or {}
            aviso = await ev('document.querySelector("#notificacion-texto").textContent') or ''
            estado_aviso = await ev('document.querySelector("#estado-carpetas-fuentes")?.textContent || ""') or ''
            comprobar('Carpetas (sincronizar): si la revisión falla, la barra queda llena y en naranja con «Falló: carpetas» y el aviso dice el motivo',
                      b.get('fallo') and b.get('valor') == 100 and b.get('texto') == 'Falló: carpetas' and 'Carpetas: Hay que volver a conectar Microsoft 365' in aviso, f'{b} {aviso}')
            comprobar('Carpetas (Estado de las fuentes): el último fallo sale en naranja («Carpetas, último aviso: …»)',
                      'Carpetas, último aviso: Hay que volver a conectar Microsoft 365' in estado_aviso, estado_aviso)
            await ev('window.__carpetas.fallarPagina = null; window.__carpetas.codigoFallo = null; document.querySelector("#barra-sincronizacion-cerrar")?.click(); 0')
            await ev('document.querySelector("#notificacion-texto").textContent = ""; document.querySelector("#boton-sincronizar").click(); 0')
            await esperar_hasta(A, 'document.querySelector("#notificacion-texto").textContent !== ""', 10000)
            await A.esperar(600)
            revisadas = await ev('document.querySelector("#texto-estado-carpetas")?.textContent || ""') or ''
            comprobar('Carpetas (Estado de las fuentes): «Carpetas del aula: Revisadas hoy a las HH:MM (hace …)» y, tras una revisión buena, sin aviso',
                      re.fullmatch(r'Revisadas hoy a las \d\d:\d\d \(hace [^)]+\)\.', revisadas.strip()) is not None and not await ev('!!document.querySelector("#estado-carpetas-fuentes")'), revisadas)

            # Dos dispositivos: B marca como visto y la tarjeta de A se queda sin novedades
            pestana_b, conexion_b = await abrir_otra_pestana(navegador_cdp, contexto, url + '#estudios/fuentes', guiones)
            await esperar_panel_listo(pestana_b, url)
            await ev('window.__latenciaMs = 1; window.__retrasoEventosMs = 5; location.hash = "#estudios/fuentes"; 0', pestana_b)
            await pestana_b.esperar(800)
            antes_a = len(await ev('[...document.querySelectorAll(".novedad-carpetas")]') or [])
            await ev('document.querySelector(\'[data-accion="marcar-carpetas-vistas"]\')?.click(); 0', pestana_b)
            await A.esperar(1200)
            t = await tarjeta()
            comprobar('Carpetas (dos dispositivos): «Marcar como visto» en uno deja la tarjeta del otro sin novedades ni aviso (la foto sigue)',
                      antes_a > 0 and await ev('document.querySelectorAll(".novedad-carpetas").length') == 0 and 'Hay novedades sin ver' not in t.get('cabecera', '')
                      and await ev('store.list("snapshotCarpetas").then(l => l.length > 0)'), f'{antes_a} {t.get("cabecera")}')

            # Limpieza: en la revisión completa se borran las vistas de hace más de 30 días (las recientes se quedan)
            await ev('''(async () => { const hace = (d) => new Date(Date.now() - d * 86400000).toISOString();
                await store.set("novedadesCarpetas", "vieja-vista", { id: "vieja-vista", tipo: "nuevo", idArchivo: "X1", nombre: "x", ruta: "Asignatura Uno/x", asignatura: "Asignatura Uno", modificado: hace(40), detectadaEl: hace(40), visto: true });
                await store.set("novedadesCarpetas", "reciente-vista", { id: "reciente-vista", tipo: "nuevo", idArchivo: "X2", nombre: "y", ruta: "Asignatura Uno/y", asignatura: "Asignatura Uno", modificado: hace(10), detectadaEl: hace(10), visto: true });
                await store.set("novedadesCarpetas", "vieja-sin-ver", { id: "vieja-sin-ver", tipo: "nuevo", idArchivo: "X3", nombre: "z", ruta: "Asignatura Uno/z", asignatura: "Asignatura Uno", modificado: hace(40), detectadaEl: hace(40) });
                return 0; })()''')
            await ev('revisarCarpetas({ completa: true })')
            ids = await ev('store.list("novedadesCarpetas").then(l => l.map(n => n.id))') or []
            comprobar('Carpetas: la revisión completa borra las novedades vistas de hace más de 30 días (las recientes y las sin ver se quedan)',
                      'vieja-vista' not in ids and 'reciente-vista' in ids and 'vieja-sin-ver' in ids, str(ids))

            # Móvil de 390 px con el texto al 150 %: sin scroll horizontal y objetivos de 44 px
            await A.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
            await ev('aplicarTamanoTexto(150); 0')
            await A.esperar(700)
            await ev(f'(t => t && t.classList.contains("tarjeta-plegada") && t.querySelector(".boton-plegar").click())({js_tarjeta("novedades-carpetas")}); 0')
            await A.esperar(400)
            movil = await ev(f'''(t => {{ const botones = [...t.querySelectorAll("button")].filter(b => b.getClientRects().length);
                return {{ sinScroll: document.documentElement.scrollWidth <= {ANCHO_MOVIL}, dentro: t.getBoundingClientRect().right <= {ANCHO_MOVIL},
                         botones: botones.length > 0 && botones.every(b => b.getBoundingClientRect().height >= 44 - 0.5 && b.getBoundingClientRect().width >= 44) }}; }})
                ({js_tarjeta("novedades-carpetas")})''')
            await ev('aplicarTamanoTexto(100); 0')
            await A.enviar('Emulation.clearDeviceMetricsOverride')
            comprobar('Carpetas (tarjeta): en móvil de 390 px con el texto al 150 %, sin scroll horizontal y con botones de 44 px', bool(movil) and all(movil.values()), str(movil))
            errores = [e for e in errores_canvas(A) if 'No se han podido leer las carpetas' not in str(e) and 'No se ha podido' not in str(e)]
            comprobar('Carpetas (tarjeta): sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await conexion_a.close()
            if conexion_b:
                await conexion_b.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


# Abre los grupos por carpeta plegados de las dos tarjetas de carpetas, pulsando su <summary> (M-07)
JS_ABRIR_GRUPOS_CARPETAS = 'document.querySelectorAll("details.grupo-carpetas:not([open]) > summary").forEach(s => s.click()); 0'
# Abre los «Detalles» plegados de cada fila (M-07, paso 4: cuándo se detectó, la ruta, la fecha del archivo y lo de antes)
JS_ABRIR_DETALLES_CARPETAS = 'document.querySelectorAll("details.detalle-carpetas:not([open]) > summary").forEach(s => s.click()); 0'

ALTO_MAXIMO_CASILLA_FILA = 48   # La casilla mide 44 px; estirada por el texto de al lado mediría mucho más (I-17)


async def probar_pendientes_carpetas_interfaz(nav, url=URL_PANEL, fecha_simulada=None):
    """I-19, parte visual: la tarjeta «Por revisar» (desde M-07, aparte de las novedades y con sus archivos en grupos
    por carpeta, plegados), el check con su foco y «Deshacer», el anuncio, la línea de Hoy, el aviso de la tarjeta
    plegada, la última revisión completa, la ayuda de Ajustes y el diseño a 360 px y de 600 a 1000 px. Todo inventado;
    los documentos se escriben directos."""
    nombre_largo = 'Apuntes inventados con un nombre bastante largo para que ocupe varias líneas de texto.pdf'
    pendiente = lambda n, detectado, **extra: {'id': f'p-inventado-{n}', 'idArchivo': f'ID-PEND-{n}', 'nombre': f'Pendiente {n} inventado.pdf',
                                              'ruta': f'Asignatura Uno/Tema/Pendiente {n} inventado.pdf', 'asignatura': 'Asignatura Uno',
                                              'modificado': '2025-10-01T09:00:00Z', 'detectadoEl': detectado, **extra}
    # Siete por revisar, detectados de más nuevo (0) a más viejo (6); el 6 ya no está; uno revisado que no sale
    pendientes = [pendiente(n, f'2026-11-09T1{9 - n}:00:00.000Z') for n in range(6)]
    pendientes[0]['nombre'] = nombre_largo
    pendientes.append(pendiente(6, '2026-11-09T12:00:00.000Z', ausenteDesde='2026-11-09T18:30:00.000Z'))
    pendientes.append(pendiente(7, '2026-11-09T11:00:00.000Z', revisadoEl='2026-11-09T11:30:00.000Z'))
    novedad = lambda id_archivo, nombre: {'id': f'nuevo-{id_archivo}', 'tipo': 'nuevo', 'idArchivo': id_archivo, 'nombre': nombre, 'ruta': f'Asignatura Uno/{nombre}',
                                          'asignatura': 'Asignatura Uno', 'modificado': '2025-10-01T09:00:00Z', 'detectadaEl': '2026-11-09T19:00:00.000Z'}
    novedades = [novedad('ID-PEND-1', 'Pendiente 1 inventado.pdf'), novedad('ID-SIN-PENDIENTE', 'Otro nuevo inventado.pdf')]
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [JS_BASE_DOS_DISPOSITIVOS, js_conector_carpetas([])]
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, guiones)
        try:
            ev = lambda expresion: evaluar_o_nada(A, expresion)
            await ev(f'window.__latenciaMs = 1; window.__retrasoEventosMs = 5; guardarAjuste({{ carpetaAula: {json.dumps(CARPETA_AULA_INVENTADA)}, '
                     'carpetasRevisionCompletaEl: "2026-11-09T18:45:00.000Z", carpetasRevisadasEl: "2026-11-09T18:45:00.000Z" })')
            for documento in pendientes:
                await ev(f'store.set("pendientesCarpetas", {json.dumps(documento["id"])}, {json.dumps(documento, ensure_ascii=False)})')
            for documento in novedades:
                await ev(f'store.set("novedadesCarpetas", {json.dumps(documento["id"])}, {json.dumps(documento, ensure_ascii=False)})')
            await ev('location.hash = "#estudios/fuentes"; 0')
            await esperar_hasta(A, '!!document.querySelector("[data-plegable=por-revisar-carpetas]")', 5000)
            await A.esperar(400)

            # 1) Plegada: el contador dice cuántos hay por revisar y el aviso, sin repetir el número, «Hay archivos sin
            #    revisar» (v30); desde M-07, en su tarjeta, y el contador de Novedades ya
            #    no los suma (solo la otra novedad)
            plegada = await estado_tarjeta(A, 'por-revisar-carpetas') or {}
            novedades_plegada = await estado_tarjeta(A, 'novedades-carpetas') or {}
            comprobar('Carpetas, por revisar: con la tarjeta «Por revisar» plegada, el contador dice 7 y el aviso «Hay archivos sin revisar» (sin repetir el número); el de Novedades, 1',
                      plegada.get('expandida') == 'false' and plegada.get('cabecera', '') == 'Por revisar 7 Hay archivos sin revisar'
                      and novedades_plegada.get('cabecera', '').startswith('Novedades en las carpetas 1 '), f'{plegada.get("cabecera")} | {novedades_plegada.get("cabecera")}')

            # 2) La lista: título, 5 visibles y el resto tras el botón; cada línea empieza por «Detectado el», la fecha del
            #    archivo va aparte, el borrado dice «ya no está», la casilla se llama «Revisado: nombre»; el «nuevo» de un
            #    archivo por revisar no se repite abajo; y la última revisión completa
            #    Desde M-07: los 7 en el grupo «Asignatura Uno (7)», plegado; «visibles» son los de antes de abrirlo
            await ev('abrirTarjetaQueContiene(document.querySelector("[data-plegable=por-revisar-carpetas] .tarjeta-cabecera")); '
                     'abrirTarjetaQueContiene(document.querySelector("[data-plegable=novedades-carpetas] .tarjeta-cabecera")); 0')
            await A.esperar(200)
            plegado = await ev('''(g => g && { abierto: g.open, resumen: g.querySelector("summary").textContent.trim(), alto: Math.round(g.querySelector("summary").getBoundingClientRect().height),
                seVen: [...g.querySelectorAll(".pendiente-carpetas")].filter(li => li.checkVisibility()).length })
                (document.querySelector("[data-plegable=por-revisar-carpetas] details.grupo-carpetas"))''') or {}
            await ev('(s => { s.focus(); s.click(); })(document.querySelector("[data-plegable=por-revisar-carpetas] details.grupo-carpetas > summary")); 0')
            await ev(JS_ABRIR_DETALLES_CARPETAS)   # Desde M-07 (paso 4), «Detectado el» y las fechas van en «Detalles»
            await A.esperar(300)
            lista = await ev('''(() => {
                const t = document.querySelector("[data-plegable=por-revisar-carpetas]");
                const n = document.querySelector("[data-plegable=novedades-carpetas]");
                const listas = [...t.querySelectorAll(".lista-pendientes-carpetas")];
                const lineas = (ul) => [...ul.querySelectorAll("li")].map((li) => ({
                    primero: li.querySelector(".pendiente-carpetas-texto > span").textContent.trim(),
                    visible: li.checkVisibility(), texto: li.innerText.replace(/\\s+/g, " "),
                    etiqueta: li.querySelector("input[type=checkbox]").getAttribute("aria-label") }));
                const novedadesAbajo = [...n.querySelectorAll(".lista-novedades-carpetas .novedad-carpetas-nombre")].map((s) => s.textContent);
                return { titulo: (t.querySelector("#titulo-por-revisar-carpetas") || {}).textContent, todas: listas[0] ? lineas(listas[0]) : [],
                         listas: listas.length, foco: document.activeElement && document.activeElement.tagName,
                         novedadesAbajo, ultima: (n.querySelector("#carpetas-ultima-revision-completa") || {}).textContent || "" };
            })()''') or {}
            todas = lista.get('todas', [])
            visibles, resto = todas[:5], todas[5:]
            comprobar('Carpetas, por revisar: el título dice «Por revisar»; los 7 van en el grupo «Asignatura Uno (7)», plegado (summary de 44 px); al abrirlo se ven en orden de detección y el foco se queda en él',
                      lista.get('titulo') == 'Por revisar' and plegado.get('abierto') is False and plegado.get('resumen') == 'Asignatura Uno (7)'
                      and plegado.get('alto', 0) >= 44 and plegado.get('seVen') == 0 and lista.get('listas') == 1 and len(todas) == 7
                      and all(l['visible'] for l in todas) and lista.get('foco') == 'SUMMARY'
                      and [l['etiqueta'] for l in todas] == [f'Revisado: {d["nombre"]}' for d in pendientes[:7]], json.dumps([plegado, lista], ensure_ascii=False)[:600])
            # La fecha del archivo es de 2025: lleva el año (M-07); las de 2026, solo si hoy no es de 2026
            anio = await anio_si_no_es_el_de_hoy(A, '2026')
            anio_archivo = await anio_si_no_es_el_de_hoy(A, '2025')
            comprobar('Carpetas, por revisar: cada línea empieza por «subcarpeta · nombre» (M-07) y en «Detalles» dice «Detectado el …» y la fecha del archivo; '
                      'el borrado dice «ya no está en la carpeta»; el «nuevo» de un archivo por revisar no se repite abajo (el de otro, sí); '
                      'y se ve la última revisión completa',
                      len(visibles) == 5 and len(resto) == 2 and [l['primero'] for l in todas] == [f'Tema · {d["nombre"]}' for d in pendientes[:7]]
                      and f'Detectado el 9 nov{anio} a las 19:00' in visibles[1]['texto']
                      and f'Fecha del archivo: 1 oct{anio_archivo} a las 11:00' in visibles[1]['texto'] and 'ya no está en la carpeta' in resto[-1]['texto']
                      and not any('ya no está' in l['texto'] for l in visibles) and lista.get('novedadesAbajo') == ['Otro nuevo inventado.pdf']
                      and lista.get('ultima', '').startswith(f'Última revisión completa: 9 nov{anio} a las 19:45'), json.dumps({k: v for k, v in lista.items() if k not in ("visibles",)}, ensure_ascii=False)[:900])

            # 3) Ya no hay «Ver los N restantes» (M-07): el grupo plegado hace ese papel
            comprobar('Carpetas, por revisar: ya no sale «Ver los N restantes» (M-07: lo hace el grupo plegado)',
                      await ev('!document.querySelector("[data-accion=ver-pendientes-carpetas]")') is True)

            # 4) Marcar uno: el foco pasa a la casilla siguiente; el aviso (role=status) lo anuncia con «Deshacer»
            foco = '(e => e && (e.dataset.claveFoco || e.id || e.tagName))(document.activeElement)'
            marcar = lambda n: ev(f'(c => {{ c.focus(); c.click(); }})(document.querySelector(\'[data-pendiente-carpetas="p-inventado-{n}"]\')); 0')
            await marcar(1)
            await A.esperar(600)
            despues = await ev(foco)
            aviso = await ev('''[document.querySelector("#notificacion-texto").textContent, document.querySelector("#notificacion-texto").closest("[role=status]") !== null
                || document.querySelector("#notificacion-texto").getAttribute("role") === "status", !document.querySelector("#notificacion").hidden,
                document.querySelector("#notificacion-accion").hidden ? null : document.querySelector("#notificacion-accion").textContent]''')
            revisado = await ev('store.get("pendientesCarpetas", "p-inventado-1").then(d => d.revisadoEl || null)')
            comprobar('Carpetas, por revisar: al marcar «Revisado», el foco pasa a la casilla siguiente y el aviso (role=status) lo anuncia con «Deshacer»',
                      despues == 'revisado-carpetas-p-inventado-2' and bool(revisado)
                      and aviso == ['«Pendiente 1 inventado.pdf» revisado.', True, True, 'Deshacer'], f'{despues} {aviso} {revisado}')

            # 5) Deshacer: vuelve a la lista y el foco vuelve a su casilla, con el anuncio
            await ev('(b => { b.focus(); b.click(); })(document.querySelector("#notificacion-accion")); 0')
            await A.esperar(700)
            despues = await ev(foco)
            texto = await ev('document.querySelector("#notificacion-texto").textContent')
            revisado = await ev('store.get("pendientesCarpetas", "p-inventado-1").then(d => d.revisadoEl || null)')
            comprobar('Carpetas, por revisar: «Deshacer» lo devuelve a la lista y el foco vuelve a su casilla (y lo anuncia)',
                      despues == 'revisado-carpetas-p-inventado-1' and revisado is None and texto == '«Pendiente 1 inventado.pdf» vuelve a estar por revisar.',
                      f'{despues} {texto} {revisado}')

            # 6) El último de la lista: el foco va a la casilla anterior. Sin ninguno: al título «Por revisar» (desde M-07;
            #    antes, a «Revisión completa», que ahora está en la otra tarjeta), nunca al cuerpo
            await marcar(6)
            await A.esperar(600)
            al_ultimo = await ev(foco)
            for n in range(5):
                await ev(f'store.update("pendientesCarpetas", "p-inventado-{n}", {{ revisadoEl: "2026-11-09T20:00:00.000Z" }})')
            await A.esperar(500)
            await marcar(5)
            await A.esperar(700)
            sin_ninguno = await ev(foco)
            nada = await ev('(p => p && p.textContent.trim())(document.querySelector("[data-plegable=por-revisar-carpetas] #nada-por-revisar"))')
            comprobar('Carpetas, por revisar: si era el último, el foco va a la casilla anterior; si no queda ninguno, al título «Por revisar», que dice «Nada por revisar.»',
                      al_ultimo == 'revisado-carpetas-p-inventado-5' and sin_ninguno == 'titulo-por-revisar-carpetas' and nada == 'Nada por revisar.',
                      f'{al_ultimo} {sin_ninguno} {nada}')

            # 7) Hoy: «Archivos por revisar: N» con enlace solo si hay; el enlace lleva al título de la lista, con la tarjeta abierta
            await ev('location.hash = "#hoy"; 0')
            await A.esperar(600)
            sin_linea = await ev('!document.querySelector("#enlace-por-revisar")')
            for n in (2, 3):
                await ev(f'store.update("pendientesCarpetas", "p-inventado-{n}", {{ revisadoEl: null }})')
            await A.esperar(600)
            enlace = await ev('(a => a && [a.textContent.trim(), a.getAttribute("href")])(document.querySelector("#enlace-por-revisar"))')
            await ev('(a => { a.focus(); a.click(); })(document.querySelector("#enlace-por-revisar")); 0')
            await A.esperar(900)
            llegada = await ev('[location.hash, (document.activeElement || {}).id]')
            plegada = await estado_tarjeta(A, 'por-revisar-carpetas') or {}
            comprobar('Carpetas, por revisar: en Hoy, «Archivos por revisar: 2» con enlace (y nada si no hay); el enlace lleva al título «Por revisar», con la tarjeta abierta',
                      sin_linea is True and enlace == ['Archivos por revisar: 2', '#estudios/fuentes'] and llegada == ['#estudios/fuentes', 'titulo-por-revisar-carpetas']
                      and plegada.get('expandida') == 'true', f'{sin_linea} {enlace} {llegada} {plegada.get("expandida")}')

            # 8) Diseño: a 360 px sin desplazamiento lateral y la casilla de 44 px; de 600 a 1000 px la casilla no se estira
            #    con un nombre de varias líneas (I-17) y va arriba, junto al texto
            await ev('store.update("pendientesCarpetas", "p-inventado-0", { revisadoEl: null }); 0')
            await A.esperar(600)
            await ev(JS_ABRIR_GRUPOS_CARPETAS)
            await A.esperar(200)
            medir = '''(li => { if (!li) return null; const c = li.querySelector(".pendiente-carpetas-check").getBoundingClientRect();
                const t = li.querySelector(".pendiente-carpetas-texto").getBoundingClientRect();
                return { casilla: [Math.round(c.top - li.getBoundingClientRect().top), Math.round(c.height), Math.round(c.width)],
                         texto: Math.round(t.height), lateral: document.documentElement.scrollWidth - window.innerWidth }; })
                (document.querySelector('[data-pendiente-carpetas="p-inventado-0"]').closest("li"))'''
            medidas = {}
            try:
                for ancho in (360, 600, 800, 1000):
                    await A.enviar('Emulation.setDeviceMetricsOverride', width=ancho, height=ALTO_ESCRITORIO, deviceScaleFactor=1, mobile=ancho < 500)
                    await A.esperar(500)
                    medidas[ancho] = await ev(medir)
            finally:
                await A.enviar('Emulation.clearDeviceMetricsOverride')
            estrecho = medidas.get(360) or {}
            comprobar('Carpetas, por revisar: a 360 px no hay desplazamiento lateral y la casilla «Revisado» mide al menos 44 px de alto',
                      estrecho.get('lateral', 1) <= 0 and estrecho.get('casilla', [0, 0])[1] >= 44, str(medidas))
            comprobar('Carpetas, por revisar: de 600 a 1000 px, con un nombre de varias líneas, la casilla no se estira (≤ 48 px) y va arriba, junto al texto',
                      all(m and m['texto'] > 44 and 44 <= m['casilla'][1] <= ALTO_MAXIMO_CASILLA_FILA and m['casilla'][0] <= 8 for m in (medidas.get(a) for a in (600, 800, 1000))),
                      str(medidas))

            # 9) La ayuda del campo «Carpeta del aula»
            await ev('location.hash = "#ajustes/fuentes"; 0')
            await esperar_hasta(A, '!!document.querySelector("#ayuda-carpeta-aula")', 5000)
            ayuda = await ev('document.querySelector("#ayuda-carpeta-aula").textContent') or ''
            errores = [e for e in errores_canvas(A) if 'No se han podido leer las carpetas' not in str(e)]
            comprobar('Carpetas, por revisar: la ayuda de «Carpeta del aula» pide el nombre del OneDrive del profesor (no el que ves tú) y avisa de que '
                      'Microsoft puede tardar horas; y sin errores de JavaScript en toda la prueba',
                      'OneDrive del profesor' in ayuda and 'no el que ves tú' in ayuda and 'tardar horas' in ayuda and not errores, f'{ayuda} {errores[:3]}')
        finally:
            await conexion_a.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


async def probar_pendientes_carpetas_tras_v24(nav, url=URL_PANEL, fecha_simulada=None):
    """I-19, lo que salió en la prueba real de la v24 (todo inventado, 17 archivos detectados a la vez como entonces):
    el aviso de Hoy se ve sin desplazarse; al marcar con el ratón se ve dónde queda el foco (y con el teclado); y
    «Marcar los N como revisados» con «Deshacer», que no toca los ya revisados ni el check de otro dispositivo."""
    DETECTADO = '2026-11-09T21:24:42.097Z'
    YA_REVISADO = '2026-11-09T20:00:00.000Z'
    documento = lambda n, **extra: {'id': f'p-real-{n:02d}', 'idArchivo': f'ID-REAL-{n}', 'nombre': f'Archivo {n} inventado.pdf',
                                    'ruta': f'Asignatura Uno/Tema/Archivo {n} inventado.pdf', 'asignatura': 'Asignatura Uno',
                                    'modificado': '2026-11-03T08:08:51.000Z', 'detectadoEl': DETECTADO, **extra}
    # Como en la db real: unos sin revisadoEl y otros con revisadoEl null (marcados y deshechos); y uno ya revisado
    documentos = [documento(n, **({'revisadoEl': None} if n % 2 else {})) for n in range(17)] + [documento(17, revisadoEl=YA_REVISADO)]
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [JS_BASE_DOS_DISPOSITIVOS, js_conector_carpetas([])]
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, guiones)
        conexion_b = conexion_c = None
        try:
            ev = lambda expresion, pestana=A: evaluar_o_nada(pestana, expresion)
            await ev(f'window.__latenciaMs = 1; window.__retrasoEventosMs = 5; guardarAjuste({{ carpetaAula: {json.dumps(CARPETA_AULA_INVENTADA)} }})')
            for d in documentos:
                await ev(f'store.set("pendientesCarpetas", {json.dumps(d["id"])}, {json.dumps(d, ensure_ascii=False)})')
            await A.esperar(400)

            # 1) Hoy recién abierto (1360 × 1000, con el cajón): «Archivos por revisar: 17» arriba, visible sin desplazarse,
            #    antes del foco de hoy; y una sola vez en la página
            B, conexion_b = await abrir_otra_pestana(navegador_cdp, contexto, url + '#hoy', guiones)
            await esperar_panel_listo(B, url)
            await B.esperar(1200)
            hoy = await evaluar_o_nada(B, '''(a => a && { texto: a.textContent.trim(), abajo: Math.round(a.getBoundingClientRect().bottom), alto: innerHeight,
                antesDelFoco: (a.compareDocumentPosition(document.querySelector("#contenido .tarjeta")) & Node.DOCUMENT_POSITION_FOLLOWING) > 0,
                veces: [...document.querySelectorAll("#contenido a")].filter((e) => /Archivos por revisar/.test(e.textContent)).length,
                altoEnlace: Math.round(a.getBoundingClientRect().height) })(document.querySelector("#enlace-por-revisar"))''')
            comprobar('Carpetas, prueba real: en Hoy recién abierto, «Archivos por revisar: 17» está arriba y se ve sin desplazarse (una sola vez, 44 px)',
                      bool(hoy) and hoy['texto'] == 'Archivos por revisar: 17' and hoy['abajo'] <= hoy['alto'] and hoy['antesDelFoco']
                      and hoy['veces'] == 1 and hoy['altoEnlace'] >= 44, str(hoy))
            await conexion_b.close()
            conexion_b = None

            # 2) Marcar con el ratón (clic de verdad): el foco pasa a la casilla siguiente y se DIBUJA el recuadro; el archivo
            #    sale de la lista y sale el aviso. Con el teclado (Espacio), igual. «Deshacer» con el ratón: foco y recuadro
            #    en su casilla
            await ev('location.hash = "#estudios/fuentes"; 0')
            await esperar_hasta(A, '!!document.querySelector("#titulo-por-revisar-carpetas")', 5000)
            await ev('(t => { abrirTarjetaQueContiene(t); t.scrollIntoView({ block: "start" }); })(document.querySelector("#titulo-por-revisar-carpetas")); 0')
            await ev(JS_ABRIR_GRUPOS_CARPETAS)   # Desde M-07, los archivos van en un grupo plegado
            await A.esperar(400)

            async def clic(selector):
                """Un clic de ratón de verdad en el centro del elemento (nada si no está: con el código anterior falta el botón)."""
                await ev(f'document.querySelector({json.dumps(selector)})?.scrollIntoView({{ block: "center" }}); 0')
                await A.esperar(200)
                centro = await ev(f'(e => e && (r => [r.left + r.width / 2, r.top + r.height / 2])(e.getBoundingClientRect()))(document.querySelector({json.dumps(selector)}))')
                if not centro:
                    return
                for tipo in ('mousePressed', 'mouseReleased'):
                    await A.enviar('Input.dispatchMouseEvent', type=tipo, x=centro[0], y=centro[1], button='left', clickCount=1)
                await A.esperar(900)

            estado = '''(() => { const a = document.activeElement;
                return { foco: a && (a.dataset.claveFoco || a.id || a.tagName), recuadro: a ? getComputedStyle(a).outlineStyle : null,
                         titulo: (document.querySelector("[data-plegable=por-revisar-carpetas] .contador-texto") || {}).textContent || null,
                         aviso: document.querySelector("#notificacion").hidden ? null : document.querySelector("#notificacion-texto").textContent,
                         deshacer: document.querySelector("#notificacion-accion").hidden ? null : document.querySelector("#notificacion-accion").textContent }; })()'''
            await clic('[data-pendiente-carpetas="p-real-01"]')
            con_raton = await ev(estado) or {}
            await A.enviar('Input.dispatchKeyEvent', type='keyDown', key=' ', code='Space', windowsVirtualKeyCode=32, text=' ')
            await A.enviar('Input.dispatchKeyEvent', type='keyUp', key=' ', code='Space', windowsVirtualKeyCode=32)
            await A.esperar(900)
            con_teclado = await ev(estado) or {}
            comprobar('Carpetas, prueba real: al marcar con el ratón, el foco pasa a la casilla siguiente CON el recuadro de foco dibujado, el archivo sale y sale el aviso; con el teclado, igual',
                      con_raton.get('foco') == 'revisado-carpetas-p-real-10' and con_raton.get('recuadro') == 'solid' and con_raton.get('titulo') == '16'
                      and con_raton.get('aviso') == '«Archivo 1 inventado.pdf» revisado.' and con_raton.get('deshacer') == 'Deshacer'
                      and con_teclado.get('foco') == 'revisado-carpetas-p-real-11' and con_teclado.get('recuadro') == 'solid' and con_teclado.get('titulo') == '15',
                      f'{con_raton} {con_teclado}')
            await clic('#notificacion-accion')
            deshecho = await ev(estado) or {}
            comprobar('Carpetas, prueba real: «Deshacer» con el ratón devuelve el archivo y el foco a su casilla, con el recuadro dibujado',
                      deshecho.get('foco') == 'revisado-carpetas-p-real-10' and deshecho.get('recuadro') == 'solid' and deshecho.get('titulo') == '16', str(deshecho))

            # 3) «Marcar los 16 como revisados» (44 px, nombre claro): marca los 16 (también los de «Ver los restantes») con
            #    el mismo momento, no toca el ya revisado, avisa «16 archivos revisados.» con «Deshacer» y el foco va al
            #    título «Por revisar», con el recuadro (desde M-07; antes, a «Revisión completa», que está en la otra tarjeta)
            C, conexion_c = await abrir_otra_pestana(navegador_cdp, contexto, url + '#hoy', guiones)
            await esperar_panel_listo(C, url)
            await evaluar_o_nada(C, 'window.__latenciaMs = 1; window.__retrasoEventosMs = 5; 0')
            boton = await ev('''(b => b && [b.textContent.trim(), Math.round(b.getBoundingClientRect().height), b.tagName, b.type])(document.querySelector("[data-accion=marcar-todos-carpetas]"))''')
            antes = {d['id']: d for d in await ev('store.list("pendientesCarpetas")') or []}
            await clic('[data-accion="marcar-todos-carpetas"]')
            todos = await ev(estado) or {}
            despues = {d['id']: d for d in await ev('store.list("pendientesCarpetas")') or []}
            marcados = [i for i, d in antes.items() if not d.get('revisadoEl')]
            momentos = {despues.get(i, {}).get('revisadoEl') for i in marcados}
            comprobar('Carpetas, prueba real: «Marcar los 16 como revisados» (botón de 44 px) marca los 16 con el mismo momento, no toca el ya revisado, '
                      'avisa «16 archivos revisados.» con «Deshacer» y deja el foco, con recuadro, en el título «Por revisar» (contador 0)',
                      boton == ['Marcar los 16 como revisados', 44, 'BUTTON', 'button'] and len(marcados) == 16 and len(momentos) == 1 and None not in momentos
                      and despues.get('p-real-17', {}).get('revisadoEl') == YA_REVISADO and todos.get('aviso') == '16 archivos revisados.'
                      and todos.get('deshacer') == 'Deshacer' and todos.get('foco') == 'titulo-por-revisar-carpetas' and todos.get('recuadro') == 'solid'
                      and todos.get('titulo') == '0', f'{boton} {len(marcados)} {momentos} {todos}')

            # 4) Otro dispositivo marca uno de ellos por su cuenta (otro momento) antes de que A deshaga. «Deshacer» de A
            #    devuelve exactamente los suyos: ni el ya revisado ni el que marcó el otro
            momento_a = next(iter(momentos), None)
            await evaluar_o_nada(C, 'deshacerPendienteCarpetasRevisado("p-real-05").then(() => marcarPendienteCarpetasRevisado("p-real-05", "2026-11-09T22:30:00.000Z"))')
            await A.esperar(800)
            await clic('#notificacion-accion')
            final = {d['id']: d for d in await ev('store.list("pendientesCarpetas")') or []}
            en_c = {d['id']: d for d in await evaluar_o_nada(C, 'store.list("pendientesCarpetas")') or []}
            vuelta = await ev(estado) or {}
            devueltos = [i for i in marcados if not final.get(i, {}).get('revisadoEl')]
            comprobar('Carpetas, prueba real: «Deshacer» devuelve exactamente los que marcó (15), no el ya revisado ni el que marcó otro dispositivo; '
                      'el foco vuelve al botón, con recuadro, y lo anuncia',
                      bool(momento_a) and sorted(devueltos) == sorted(i for i in marcados if i != 'p-real-05')
                      and final.get('p-real-05', {}).get('revisadoEl') == '2026-11-09T22:30:00.000Z' and en_c.get('p-real-05', {}).get('revisadoEl') == '2026-11-09T22:30:00.000Z'
                      and final.get('p-real-17', {}).get('revisadoEl') == YA_REVISADO and vuelta.get('titulo') == '15'
                      and vuelta.get('foco') == 'marcar-todos-carpetas' and vuelta.get('recuadro') == 'solid'
                      and vuelta.get('aviso') == '15 archivos vuelven a estar por revisar.', f'{len(devueltos)} {final.get("p-real-05")} {vuelta}')
            errores = [e for e in errores_canvas(A) if 'No se han podido leer las carpetas' not in str(e)]
            comprobar('Carpetas, prueba real: sin errores de JavaScript tras marcar todos y deshacer, y el botón dice «Marcar los 15 como revisados»',
                      not errores and await ev('(b => b && b.textContent.trim())(document.querySelector("[data-accion=marcar-todos-carpetas]"))') == 'Marcar los 15 como revisados',
                      str(errores[:3]))
        finally:
            await conexion_a.close()
            for conexion in (conexion_b, conexion_c):
                if conexion:
                    await conexion.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)



# Recibe la carpeta principal, un número y lo que cambia; devuelve un documento por revisar inventado (M-07)
def pendiente_inventado_m07(carpeta, n, detectado, **extra):
    ruta = f'{carpeta}/Tema/Por revisar {n}.pdf' if carpeta != '(raíz)' else f'Por revisar {n}.pdf'
    return {'id': f'p-m07-{n}', 'idArchivo': f'ID-M07-{n}', 'nombre': f'Por revisar {n}.pdf', 'ruta': ruta, 'asignatura': carpeta,
            'modificado': '2026-11-01T09:00:00Z', 'detectadoEl': detectado, **extra}


# Recibe el tipo, la carpeta principal, un número y lo que cambia; devuelve una novedad inventada sin ver (M-07)
def novedad_inventada_m07(tipo, carpeta, n, **extra):
    ruta = f'{carpeta}/Tema/Novedad {n}.pdf' if carpeta != '(raíz)' else f'Novedad {n}.pdf'
    return {'id': f'n-m07-{n}', 'tipo': tipo, 'idArchivo': f'ID-NOV-M07-{n}', 'nombre': f'Novedad {n}.pdf', 'ruta': ruta, 'asignatura': carpeta,
            'modificado': f'2026-11-0{n % 9 + 1}T09:00:00Z', 'detectadaEl': '2026-11-09T19:00:00.000Z', **extra}


async def escribir_carpetas_inventadas(ev, pendientes, novedades):
    """Escribe directos los documentos por revisar y las novedades inventados (con la carpeta del aula en Ajustes)."""
    await ev(f'guardarAjuste({{ carpetaAula: {json.dumps(CARPETA_AULA_INVENTADA)} }})')
    for d in pendientes:
        await ev(f'store.set("pendientesCarpetas", {json.dumps(d["id"])}, {json.dumps(d, ensure_ascii=False)})')
    for d in novedades:
        await ev(f'store.set("novedadesCarpetas", {json.dumps(d["id"])}, {json.dumps(d, ensure_ascii=False)})')


async def probar_carpetas_dos_tarjetas(nav, url=URL_PANEL, fecha_simulada=None):
    """M-07, paso 3 (todo inventado): «Por revisar» y «Novedades en las carpetas» son dos tarjetas seguidas, cada una
    con su contador y su aviso plegada; sin carpeta del aula no sale «Por revisar»; el enlace de Hoy abre «Por revisar»
    con el foco en su título, que se ve sin desplazarse."""
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [JS_BASE_DOS_DISPOSITIVOS, js_conector_carpetas([])]
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, guiones)
        try:
            ev = lambda expresion: evaluar_o_nada(A, expresion)
            await ev('window.__latenciaMs = 1; window.__retrasoEventosMs = 5; 0')
            await escribir_carpetas_inventadas(ev, [pendiente_inventado_m07('Asignatura Uno', n, f'2026-11-09T1{n}:00:00.000Z') for n in (1, 2)],
                                               [novedad_inventada_m07('modificado', 'Asignatura Dos', 1)])
            await ev('location.hash = "#estudios/fuentes"; 0')
            await esperar_hasta(A, '!!document.querySelector("[data-plegable=por-revisar-carpetas]")', 5000)
            await A.esperar(400)

            # 1) Dos tarjetas seguidas, primero «Por revisar»; las dos plegadas por defecto, cada una con su contador
            #    (el de Novedades ya no suma lo por revisar) y su aviso: naranja en una, azul en la otra
            orden = await ev(f'({js_tarjeta("por-revisar-carpetas")}?.nextElementSibling === {js_tarjeta("novedades-carpetas")})')
            por_revisar = await estado_tarjeta(A, 'por-revisar-carpetas') or {}
            novedades = await estado_tarjeta(A, 'novedades-carpetas') or {}
            cortos = await ev('''["por-revisar-carpetas", "novedades-carpetas"].map(c => [...document.querySelectorAll(`[data-plegable="${c}"] .tarjeta-cabecera :is(.aviso-plegada, .info-plegada)`)]
                .map(e => e.className + ": " + e.textContent.trim()))''')
            comprobar('Dos tarjetas (M-07): «Por revisar» y luego «Novedades en las carpetas», seguidas y plegadas, cada una con su contador (2 y 1)',
                      orden is True and por_revisar.get('expandida') == 'false' and novedades.get('expandida') == 'false'
                      and por_revisar.get('cabecera', '').startswith('Por revisar 2 ') and novedades.get('cabecera', '').startswith('Novedades en las carpetas 1 '),
                      f'{orden} {por_revisar.get("cabecera")} | {novedades.get("cabecera")}')
            comprobar('Dos tarjetas (M-07): plegadas, «Por revisar» avisa en naranja «Hay archivos sin revisar» (el número, solo en el contador) y Novedades dice en azul «Hay novedades sin ver»',
                      cortos == [['aviso-plegada: Hay archivos sin revisar'], ['info-plegada: Hay novedades sin ver']], str(cortos))

            # 2) El enlace de Hoy abre «Por revisar» (sin cambiar lo guardado) con el foco en su título, que se ve sin desplazarse
            await ev('location.hash = "#hoy"; 0')
            await esperar_hasta(A, '!!document.querySelector("#enlace-por-revisar")', 5000)
            await A.esperar(300)
            await ev('(a => { a.focus(); a.click(); })(document.querySelector("#enlace-por-revisar")); 0')
            await A.esperar(900)
            llegada = await ev('''(t => ({ foco: document.activeElement && document.activeElement.id, texto: document.activeElement && document.activeElement.textContent.trim(),
                seVe: t ? t.getBoundingClientRect().top >= 0 && t.getBoundingClientRect().bottom <= innerHeight : false }))(document.querySelector("#titulo-por-revisar-carpetas"))''') or {}
            abierta = await estado_tarjeta(A, 'por-revisar-carpetas') or {}
            guardado = await ev('JSON.parse(localStorage.getItem("panel-dispositivo:plegados") || "{}")["por-revisar-carpetas"] ?? null')
            comprobar('Dos tarjetas (M-07): el enlace de Hoy abre «Por revisar» con el foco en su título, que se ve sin desplazarse (lo guardado no cambia)',
                      llegada == {'foco': 'titulo-por-revisar-carpetas', 'texto': 'Por revisar', 'seVe': True} and abierta.get('expandida') == 'true' and guardado is None,
                      f'{llegada} {abierta.get("expandida")} {guardado}')

            # 3) Sin nada por revisar: la tarjeta sigue, con «Nada por revisar.», contador 0 y sin aviso plegada
            await ev('marcarPendientesCarpetasRevisados(["p-m07-1", "p-m07-2"]).then(() => 0)')
            await A.esperar(600)
            vacia = await estado_tarjeta(A, 'por-revisar-carpetas') or {}
            nada = await ev('(p => p && p.textContent.trim())(document.querySelector("#nada-por-revisar"))')
            comprobar('Dos tarjetas (M-07): sin nada por revisar, «Por revisar» sigue, con contador 0, «Nada por revisar.» y sin aviso',
                      vacia.get('cabecera') == 'Por revisar 0' and nada == 'Nada por revisar.'
                      and await ev(f'!{js_tarjeta("por-revisar-carpetas")}.hasAttribute("data-aviso-plegada")') is True, f'{vacia.get("cabecera")} {nada}')

            # 4) Sin carpeta del aula, no sale «Por revisar» (Estudios se ve como antes)
            await ev('guardarAjuste({ carpetaAula: null }).then(() => programarRepintado())')
            await A.esperar(600)
            sin_carpeta = [await ev(f'!!{js_tarjeta("por-revisar-carpetas")}'), (await estado_tarjeta(A, 'novedades-carpetas') or {}).get('cabecera', '')]
            comprobar('Dos tarjetas (M-07): sin carpeta del aula no sale «Por revisar»; Novedades sí, con «Escribe el nombre…»',
                      sin_carpeta[0] is False and 'Escribe el nombre de la carpeta del aula en Ajustes' in sin_carpeta[1], str(sin_carpeta))
            errores = [e for e in errores_canvas(A) if 'No se han podido leer las carpetas' not in str(e)]
            comprobar('Dos tarjetas (M-07): sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await conexion_a.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


async def probar_carpetas_categorias_y_grupos(nav, url=URL_PANEL, fecha_simulada=None):
    """M-07, paso 3 (todo inventado): Novedades por categorías (Nuevos, Modificados, Eliminados; la vacía no sale; el
    renombrado, el movido y la carpeta movida en Modificados); los grupos por carpeta principal, en su orden, plegados
    al empezar y abiertos tras repintar, con un <summary> de 44 px; y el foco cuando un grupo se queda vacío."""
    pendientes = [pendiente_inventado_m07('Asignatura Beta', 1, '2026-11-09T10:00:00.000Z'),
                  pendiente_inventado_m07('Asignatura Beta', 2, '2026-11-09T09:00:00.000Z'),
                  pendiente_inventado_m07('Asignatura Alfa', 3, '2026-11-09T08:00:00.000Z'),
                  pendiente_inventado_m07('(raíz)', 4, '2026-11-09T12:00:00.000Z'),       # La más reciente, pero «(raíz)» va la última
                  pendiente_inventado_m07('Asignatura Gamma', 5, '2026-11-09T10:00:00.000Z')]  # Empata con Beta: por orden alfabético
    movida = lambda n: novedad_inventada_m07('movido', 'Asignatura Gamma', n, ruta=f'Asignatura Gamma/Tema nuevo/Novedad {n}.pdf',
                                             rutaAnterior=f'Asignatura Gamma/Tema viejo/Novedad {n}.pdf')
    novedades = [novedad_inventada_m07('nuevo', 'Asignatura Zeta', 1), novedad_inventada_m07('nuevo', '(raíz)', 2),
                 novedad_inventada_m07('nuevo', 'Asignatura Alfa', 3),
                 novedad_inventada_m07('modificado', 'Asignatura Beta', 4),
                 novedad_inventada_m07('renombrado', 'Asignatura Beta', 5, nombreAnterior='Antes 5.pdf'),
                 novedad_inventada_m07('movido', 'Asignatura Alfa', 6, rutaAnterior='Asignatura Alfa/Otro/Novedad 6.pdf'),
                 movida(7), movida(8), movida(9)]
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [JS_BASE_DOS_DISPOSITIVOS, js_conector_carpetas([])]
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, guiones)
        try:
            ev = lambda expresion: evaluar_o_nada(A, expresion)
            await ev('window.__latenciaMs = 1; window.__retrasoEventosMs = 5; 0')
            await escribir_carpetas_inventadas(ev, pendientes, novedades)
            await ev('location.hash = "#estudios/fuentes"; 0')
            await esperar_hasta(A, '!!document.querySelector("[data-plegable=por-revisar-carpetas]")', 5000)
            await A.esperar(400)
            for clave in ('por-revisar-carpetas', 'novedades-carpetas'):
                await ev(f'abrirTarjetaQueContiene({js_tarjeta(clave)}.querySelector(".tarjeta-cabecera")); 0')
            await A.esperar(300)
            # Lo que hay en una tarjeta: sus categorías (h3) y, por grupo, su <summary>, si está abierto, su alto y sus chips
            leer = lambda clave: ev(f'''(t => ({{ categorias: [...t.querySelectorAll("h3")].map(h => h.textContent),
                grupos: [...t.querySelectorAll("details.grupo-carpetas")].map(g => ({{ resumen: g.querySelector("summary").textContent.trim(), abierto: g.open,
                  alto: Math.round(g.querySelector("summary").getBoundingClientRect().height),
                  categoria: (g.closest(".grupos-carpetas").previousElementSibling || {{}}).textContent || null,
                  chips: [...g.querySelectorAll(".chip")].map(c => c.textContent) }})) }}))({js_tarjeta(clave)})''')

            # 1) Categorías con su número; sin eliminados, «Eliminados» no sale; renombrado, movido y carpeta movida en Modificados
            n = await leer('novedades-carpetas') or {}
            modificados = [g for g in n.get('grupos', []) if g['categoria'] == 'Modificados (4)']
            comprobar('Categorías (M-07): «Nuevos (3)» y «Modificados (4)», en ese orden; sin eliminados, «Eliminados» no sale',
                      n.get('categorias') == ['Nuevos (3)', 'Modificados (4)'], str(n.get('categorias')))
            comprobar('Categorías (M-07): el renombrado, el movido y la carpeta movida (3 archivos) van en «Modificados»',
                      sorted(c for g in modificados for c in g['chips']) == ['carpeta', 'modificado', 'movido', 'renombrado'], str(modificados))

            # 2) Orden de los grupos: Novedades por orden alfabético; «Por revisar», lo detectado más reciente primero (si
            #    empatan, alfabético); «(raíz)» siempre el último
            p = await leer('por-revisar-carpetas') or {}
            comprobar('Grupos (M-07): en Novedades, por orden alfabético y «(raíz)» el último («Nuevos»: Alfa, Zeta, (raíz); «Modificados»: Alfa, Beta, Gamma)',
                      [g['resumen'] for g in n.get('grupos', [])] == ['Asignatura Alfa (1)', 'Asignatura Zeta (1)', '(raíz) (1)',
                                                                       'Asignatura Alfa (1)', 'Asignatura Beta (2)', 'Asignatura Gamma (1)'], str(n.get('grupos')))
            comprobar('Grupos (M-07): en «Por revisar», primero lo detectado más reciente, con empate alfabético, y «(raíz)» el último',
                      [g['resumen'] for g in p.get('grupos', [])] == ['Asignatura Beta (2)', 'Asignatura Gamma (1)', 'Asignatura Alfa (1)', '(raíz) (1)'],
                      str(p.get('grupos')))

            # 3) Empiezan plegados, su <summary> mide 44 px y uno abierto sigue abierto tras repintar
            todos = n.get('grupos', []) + p.get('grupos', [])
            await ev(f'(s => s.click())([...{js_tarjeta("novedades-carpetas")}.querySelectorAll("details.grupo-carpetas > summary")].find(s => s.textContent.includes("Asignatura Beta")))')
            await ev('store.update("novedadesCarpetas", "n-m07-1", { detectadaEl: "2026-11-09T19:30:00.000Z" }).then(() => 0)')   # Un cambio de datos: repinta
            await A.esperar(700)
            tras = await leer('novedades-carpetas') or {}
            abiertos = [g['resumen'] for g in tras.get('grupos', []) if g['abierto']]
            comprobar('Grupos (M-07): empiezan plegados, su <summary> mide al menos 44 px, y uno abierto sigue abierto (solo ese) tras repintar',
                      len(todos) == 10 and not any(g['abierto'] for g in todos) and all(g['alto'] >= 44 for g in todos)
                      and abiertos == ['Asignatura Beta (2)'], f'{abiertos} {[g["alto"] for g in todos]}')

            # 4) Foco al marcar el único de un grupo: al <summary> del grupo siguiente; si era el último grupo, al anterior
            foco = '(e => e && (e.dataset.claveFoco || e.id || e.tagName))(document.activeElement)'
            async def marcar_en_grupo(carpeta, id_pendiente):
                await ev(f'''(s => s.click())([...{js_tarjeta("por-revisar-carpetas")}.querySelectorAll("details.grupo-carpetas:not([open]) > summary")]
                    .find(s => s.textContent.startsWith({json.dumps(carpeta)})))''')
                await A.esperar(200)
                await ev(f'(c => {{ c.focus(); c.click(); }})(document.querySelector(\'[data-pendiente-carpetas="{id_pendiente}"]\')); 0')
                await A.esperar(700)
                return await ev(foco)
            al_siguiente = await marcar_en_grupo('Asignatura Gamma', 'p-m07-5')
            al_anterior = await marcar_en_grupo('(raíz)', 'p-m07-4')
            comprobar('Grupos (M-07): al marcar el único de un grupo, el foco va al <summary> del grupo siguiente; si era el último grupo, al del anterior',
                      al_siguiente == 'grupo-por-revisar|Asignatura Alfa' and al_anterior == 'grupo-por-revisar|Asignatura Alfa', f'{al_siguiente} {al_anterior}')

            # 5) Con una novedad eliminada, sale «Eliminados (1)», la última
            await ev(f'store.set("novedadesCarpetas", "n-m07-10", {json.dumps(novedad_inventada_m07("eliminado", "Asignatura Beta", 10))})')
            await A.esperar(700)
            con_eliminado = (await leer('novedades-carpetas') or {}).get('categorias')
            comprobar('Categorías (M-07): con una novedad eliminada, sale «Eliminados (1)», la última',
                      con_eliminado == ['Nuevos (3)', 'Modificados (4)', 'Eliminados (1)'], str(con_eliminado))
            errores = [e for e in errores_canvas(A) if 'No se han podido leer las carpetas' not in str(e)]
            comprobar('Categorías y grupos (M-07): sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await conexion_a.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


NOMBRE_LARGO_M07 = 'Un nombre de archivo inventado muy largo que no cabe en una línea a 360 px de ancho ni de lejos.pdf'

# Lee cada fila de las dos tarjetas de carpetas: su primera línea, su «Detalles» (si está abierto, el alto del <summary>,
# su texto y su nombre para el lector de pantalla) y lo de dentro (M-07, paso 4)
JS_FILAS_CARPETAS = '''[...document.querySelectorAll(".pendiente-carpetas, .novedad-carpetas")].map(li => {
    const d = li.querySelector("details.detalle-carpetas"), s = d && d.querySelector("summary");
    const primera = li.querySelector(".fila-carpetas-primera, .fila-carpetas-titulo");
    return { primera: primera ? primera.textContent.replace(/\\s+/g, " ").trim() : null,
      abierto: d ? d.open : null, alto: s ? Math.round(s.getBoundingClientRect().height) : 0, nombre: s && s.getAttribute("aria-label"),
      texto: s && s.textContent.trim(), seVeDentro: d ? d.querySelector(".detalle-carpetas-contenido").checkVisibility() : null,
      dentro: d ? [...d.querySelectorAll(".detalle-carpetas-contenido > span")].map(e => e.textContent) : [] }; })'''

# Recibe la tarjeta Novedades; mide el título de una categoría con dos grupos o más y sus dos primeros grupos: tamaño de
# letra del título y del <summary>, el aire encima del título, la separación entre los dos grupos y si los colores son
# los de la tarjeta (ningún color nuevo)
JS_MEDIR_CATEGORIA = '''(t => {
    const grupos = [...t.querySelectorAll(".grupos-carpetas")].find(g => g.querySelectorAll(":scope > details.grupo-carpetas").length >= 2);
    if (!grupos) return null;
    const h = grupos.previousElementSibling, [a, b] = grupos.querySelectorAll(":scope > details.grupo-carpetas");
    const s = a.querySelector("summary"), estilo = (e) => getComputedStyle(e);
    return { titulo: h.textContent, letraTitulo: parseFloat(estilo(h).fontSize), letraGrupo: parseFloat(estilo(s).fontSize),
      aireEncima: parseFloat(estilo(h).marginTop), entreGrupos: Math.round(b.getBoundingClientRect().top - a.getBoundingClientRect().bottom),
      mismoColor: estilo(h).color === estilo(t).color && estilo(s).color === estilo(t).color };
  })'''

# Mide la fila del nombre largo: desplazamiento lateral, alto de la casilla y cuánto se sale lo de dentro por la derecha
JS_MEDIR_FILA_LARGA = '''(li => { const c = li.querySelector(".pendiente-carpetas-check").getBoundingClientRect(), r = li.getBoundingClientRect();
    return { lateral: document.documentElement.scrollWidth - innerWidth, casilla: Math.round(c.height),
      derecha: Math.round(Math.max(...[...li.querySelectorAll("*")].map(e => e.getBoundingClientRect().right)) - r.right) }; })
  (document.querySelector('[data-pendiente-carpetas="p-m07-2"]').closest("li"))'''


async def probar_carpetas_fila_y_detalle(nav, url=URL_PANEL, fecha_simulada=None):
    """M-07, paso 4 (todo inventado): cada fila dice en su primera línea «subcarpeta · nombre» (la carpeta principal la
    dice el grupo; directamente en ella o en «(raíz)», solo el nombre); lo demás va en «Detalles»,
    un <details> de 44 px plegado (cuándo se detectó, la ruta, la fecha del archivo y lo de antes) que sigue abierto
    tras repintar; a 360 px y con un nombre largo no hay desplazamiento lateral ni se estira la casilla. Además, el
    contador de Novedades va en azul (el de «Por revisar», en naranja) y el título de cada categoría se distingue de
    los grupos por carpeta: letra más grande y más aire encima, sin color nuevo."""
    pendientes = [pendiente_inventado_m07('Asignatura Uno', 1, '2026-11-09T10:00:00.000Z'),
                  pendiente_inventado_m07('Asignatura Uno', 2, '2026-11-09T09:00:00.000Z', nombre=NOMBRE_LARGO_M07,
                                          ruta=f'Asignatura Uno/Tema/{NOMBRE_LARGO_M07}')]
    novedades = [novedad_inventada_m07('nuevo', 'Asignatura Dos', 1),
                 novedad_inventada_m07('renombrado', 'Asignatura Dos', 2, nombreAnterior='Antes 2.pdf'),
                 novedad_inventada_m07('movido', 'Asignatura Tres', 3, rutaAnterior='Asignatura Tres/Otro/Novedad 3.pdf'),
                 novedad_inventada_m07('eliminado', 'Asignatura Dos', 4),
                 novedad_inventada_m07('nuevo', 'Asignatura Dos', 5, ruta='Asignatura Dos/Novedad 5.pdf'),        # Directamente en la principal
                 novedad_inventada_m07('nuevo', '(raíz)', 6),
                 novedad_inventada_m07('modificado', 'Asignatura Tres', 7, ruta='Asignatura Tres/Bloque 2/Unidad 2/Novedad 7.pdf')]
    # Tres archivos movidos de «Tema viejo» a «Tema nuevo»: son una sola fila de carpeta movida
    novedades += [novedad_inventada_m07('movido', 'Asignatura Cuatro', n, ruta=f'Asignatura Cuatro/Tema nuevo/Novedad {n}.pdf',
                                        rutaAnterior=f'Asignatura Cuatro/Tema viejo/Novedad {n}.pdf') for n in (8, 9, 10)]
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [JS_BASE_DOS_DISPOSITIVOS, js_conector_carpetas([])]
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, guiones)
        try:
            ev = lambda expresion: evaluar_o_nada(A, expresion)
            await ev('window.__latenciaMs = 1; window.__retrasoEventosMs = 5; 0')
            await escribir_carpetas_inventadas(ev, pendientes, novedades)
            await ev('location.hash = "#estudios/fuentes"; 0')
            await esperar_hasta(A, '!!document.querySelector("[data-plegable=por-revisar-carpetas]")', 5000)
            await A.esperar(400)
            for clave in ('por-revisar-carpetas', 'novedades-carpetas'):
                await ev(f'abrirTarjetaQueContiene({js_tarjeta(clave)}.querySelector(".tarjeta-cabecera")); 0')
            await ev(JS_ABRIR_GRUPOS_CARPETAS)
            await A.esperar(300)
            filas = await ev(JS_FILAS_CARPETAS) or []
            por_nombre = lambda trozo: next((f for f in filas if f['primera'] and trozo in f['primera']), {})

            # 1) Primera línea: subcarpeta y nombre, sin repetir la carpeta principal (con el tipo delante en Novedades);
            #    «Detalles» plegado, de 44 px
            comprobar('Fila (M-07): la primera línea es «subcarpeta · nombre», sin repetir la carpeta principal (en Novedades, con el tipo delante)',
                      por_nombre('Por revisar 1.pdf').get('primera') == 'Tema · Por revisar 1.pdf'
                      and por_nombre('Novedad 2.pdf').get('primera') == 'renombrado Tema · Novedad 2.pdf'
                      and por_nombre('Novedad 4.pdf').get('primera') == 'eliminado Tema · Novedad 4.pdf'
                      and por_nombre('Novedad 7.pdf').get('primera') == 'modificado Bloque 2/Unidad 2 · Novedad 7.pdf', json.dumps(filas, ensure_ascii=False)[:700])
            comprobar('Fila (M-07): directamente en la carpeta principal o en «(raíz)», la primera línea es solo el nombre',
                      por_nombre('Novedad 5.pdf').get('primera') == 'nuevo Novedad 5.pdf' and por_nombre('Novedad 6.pdf').get('primera') == 'nuevo Novedad 6.pdf',
                      json.dumps([por_nombre('Novedad 5.pdf'), por_nombre('Novedad 6.pdf')], ensure_ascii=False)[:500])
            comprobar('Fila (M-07): la carpeta movida tampoco repite la carpeta principal («Tema viejo → Tema nuevo (3 archivos)»)',
                      por_nombre('Carpeta renombrada').get('primera') == 'carpeta Carpeta renombrada o movida: Tema viejo → Tema nuevo (3 archivos)',
                      json.dumps(por_nombre('Carpeta renombrada'), ensure_ascii=False))
            comprobar('Fila (M-07): cada fila tiene «Detalles», plegado (no se ve lo de dentro), con un <summary> de 44 px y nombre «Detalles: archivo»',
                      len(filas) == 10 and all(f['abierto'] is False and f['seVeDentro'] is False and f['alto'] >= 44 and f['texto'] == 'Detalles' for f in filas)
                      and por_nombre('Novedad 2.pdf').get('nombre') == 'Detalles: Novedad 2.pdf', json.dumps(filas, ensure_ascii=False)[:700])

            # 2) Lo de dentro del detalle
            await ev('document.querySelectorAll("details.detalle-carpetas:not([open]) > summary").forEach(s => s.click()); 0')
            await A.esperar(300)
            filas = await ev(JS_FILAS_CARPETAS) or []
            anio = await anio_si_no_es_el_de_hoy(A, '2026')
            comprobar('Detalle (M-07): en «Por revisar», «Detectado el …», la ruta y «Fecha del archivo: …», y se ve al abrirlo',
                      por_nombre('Por revisar 1.pdf').get('dentro') == [f'Detectado el 9 nov{anio} a las 11:00', 'Asignatura Uno/Tema/Por revisar 1.pdf',
                                                                       f'Fecha del archivo: 1 nov{anio} a las 10:00']
                      and por_nombre('Por revisar 1.pdf').get('seVeDentro') is True, json.dumps(por_nombre('Por revisar 1.pdf'), ensure_ascii=False))
            dentro = lambda trozo: por_nombre(trozo).get('dentro') or ['']
            comprobar('Detalle (M-07): en Novedades, cuándo se detectó (lo eliminado: «Ya no estaba el …»), la ruta completa, la fecha del archivo y lo de antes '
                      '(en la carpeta movida, las dos rutas completas)',
                      dentro('Novedad 2.pdf')[-1] == 'Antes «Antes 2.pdf»' and dentro('Novedad 3.pdf')[-1] == 'Antes en Asignatura Tres/Otro/Novedad 3.pdf'
                      and dentro('Novedad 2.pdf')[0].startswith('Detectado el 9 nov') and dentro('Novedad 4.pdf')[0].startswith('Ya no estaba el 9 nov')
                      and 'Asignatura Dos/Tema/Novedad 4.pdf' in dentro('Novedad 4.pdf')
                      and any(l.startswith('Fecha del archivo: ') for l in dentro('Novedad 1.pdf'))
                      and 'Asignatura Tres/Bloque 2/Unidad 2/Novedad 7.pdf' in dentro('Novedad 7.pdf') and 'Novedad 6.pdf' in dentro('Novedad 6.pdf')
                      and dentro('Carpeta renombrada')[0] == 'Asignatura Cuatro/Tema nuevo' and dentro('Carpeta renombrada')[-1] == 'Antes en Asignatura Cuatro/Tema viejo',
                      json.dumps([por_nombre(f'Novedad {n}.pdf') for n in (1, 2, 3, 4)] + [por_nombre('Carpeta renombrada')], ensure_ascii=False)[:900])

            # 3) Un «Detalles» abierto sigue abierto tras repintar (y solo ese)
            await ev('document.querySelectorAll("details.detalle-carpetas[open] > summary").forEach(s => s.click()); 0')
            await ev('(s => s.click())(document.querySelector(\'details[data-detalle-carpetas="novedad-n-m07-2"] > summary\')); 0')
            await ev('store.update("novedadesCarpetas", "n-m07-1", { detectadaEl: "2026-11-09T19:30:00.000Z" }).then(() => 0)')   # Repinta
            await A.esperar(700)
            abiertos = await ev('[...document.querySelectorAll("details.detalle-carpetas[open]")].map(d => d.dataset.detalleCarpetas)')
            comprobar('Detalle (M-07): un «Detalles» abierto sigue abierto (solo ese) tras repintar', abiertos == ['novedad-n-m07-2'], str(abiertos))

            # 4) Contadores: Novedades en azul (información); «Por revisar», en naranja (pide hacer algo)
            contador = lambda clave: ev(f'{JS_COMO_SE_VE}({js_tarjeta(clave)}, ".tarjeta-cabecera .contador-texto")')
            contadores = [await contador('por-revisar-carpetas'), await contador('novedades-carpetas')]
            comprobar('Contadores (M-07): el de «Por revisar» en naranja (2) y el de Novedades en azul (8)',
                      [[(c['texto'], c['naranja'], c['azul']) for c in lista] for lista in contadores] == [[('2', True, False)], [('8', False, True)]],
                      str(contadores))

            # 5) Títulos de categoría: se lee categoría → carpeta → archivo
            categoria = await ev(f'{JS_MEDIR_CATEGORIA}({js_tarjeta("novedades-carpetas")})') or {}
            comprobar('Categorías (M-07): el título de categoría tiene la letra más grande que el <summary> de su grupo y más separación encima '
                      'que entre dos grupos, sin color nuevo',
                      categoria.get('letraTitulo', 0) > categoria.get('letraGrupo', 99) and categoria.get('aireEncima', 0) > categoria.get('entreGrupos', 99)
                      and categoria.get('mismoColor') is True, str(categoria))

            # 6) A 360 px, con un nombre largo: sin desplazamiento lateral, nada se sale de la fila y la casilla no se estira
            try:
                await A.enviar('Emulation.setDeviceMetricsOverride', width=360, height=ALTO_ESCRITORIO, deviceScaleFactor=1, mobile=True)
                await A.esperar(500)
                estrecho = await ev(JS_MEDIR_FILA_LARGA) or {}
            finally:
                await A.enviar('Emulation.clearDeviceMetricsOverride')
            comprobar('Fila (M-07): a 360 px y con un nombre largo, sin desplazamiento lateral, nada se sale de la fila y la casilla mide de 44 a 48 px',
                      estrecho.get('lateral', 1) <= 0 and estrecho.get('derecha', 1) <= 0 and 44 <= estrecho.get('casilla', 0) <= ALTO_MAXIMO_CASILLA_FILA,
                      str(estrecho))
            errores = [e for e in errores_canvas(A) if 'No se han podido leer las carpetas' not in str(e)]
            comprobar('Fila y detalle (M-07): sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await conexion_a.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


# Lee el buscador y las dos tarjetas de carpetas: lo escrito, la línea de resultados, dónde está el foco y el cursor, qué
# tarjetas están plegadas y qué guarda este navegador de ellas, las filas que se ven, los grupos (visibles y abiertos),
# las categorías que se ven y el botón de marcar (M-07, paso 5)
JS_LEER_BUSCADOR_CARPETAS = '''(() => {
    const campo = document.querySelector("#buscar-carpetas"), tarjeta = (c) => document.querySelector(`[data-plegable="${c}"]`);
    const guardado = JSON.parse(localStorage.getItem("panel-dispositivo:plegados") || "{}");
    const boton = document.querySelector("[data-accion=marcar-todos-carpetas]");
    return { valor: campo && campo.value, resultados: (document.querySelector("#resultados-busqueda-carpetas") || {}).textContent ?? null,
      foco: document.activeElement && document.activeElement.id, cursorAlFinal: !!campo && campo.selectionStart === campo.value.length,
      plegadas: ["por-revisar-carpetas", "novedades-carpetas"].map(c => tarjeta(c) ? tarjeta(c).classList.contains("tarjeta-plegada") : null),
      guardado: [guardado["por-revisar-carpetas"] ?? null, guardado["novedades-carpetas"] ?? null],
      filas: [...document.querySelectorAll("li[data-busqueda]")].filter(li => li.checkVisibility()).map(li => li.querySelector(".novedad-carpetas-nombre").textContent),
      grupos: [...document.querySelectorAll("details.grupo-carpetas")].filter(g => !g.hidden).map(g => g.dataset.grupoCarpetas + (g.open ? " (abierto)" : "")),
      categorias: [...document.querySelectorAll("h3.categoria-novedades-carpetas")].filter(h => !h.hidden).map(h => h.textContent),
      ocultas: document.querySelectorAll("li[data-busqueda][hidden]").length, boton: boton && !boton.hidden ? boton.textContent.trim() : null,
      resumenes: [...document.querySelectorAll("details.grupo-carpetas")].filter(g => !g.hidden).map(g => g.querySelector("summary").textContent.trim()),
      vistas: (document.querySelector("[data-accion=marcar-carpetas-vistas]") || {}).textContent || null };
  })()'''


async def probar_carpetas_buscador(nav, url=URL_PANEL, fecha_simulada=None):
    """M-07, paso 5 (todo inventado): el buscador de las carpetas. No distingue tildes ni mayúsculas y mira la ruta
    completa (buscar la asignatura encuentra sus archivos aunque la fila ya no la diga); dice cuántos hay; el foco y el
    cursor se quedan en el campo mientras escribes, también si la página se repinta; con las tarjetas plegadas, se abren
    solas las que tienen resultados (sin cambiar lo guardado) y vuelven a plegarse al quedarse sin ellos; «Marcar los N
    encontrados» y su «Deshacer» solo tocan los encontrados; al vaciar el campo todo vuelve a como estaba; sin carpeta
    del aula no sale."""
    pendientes = [pendiente_inventado_m07('Matemáticas Inventada', 1, '2026-11-09T10:00:00.000Z'),
                  pendiente_inventado_m07('Matemáticas Inventada', 2, '2026-11-09T09:00:00.000Z'),
                  pendiente_inventado_m07('Asignatura Beta', 3, '2026-11-09T08:00:00.000Z')]
    novedades = [novedad_inventada_m07('nuevo', 'Matemáticas Inventada', 1), novedad_inventada_m07('modificado', 'Asignatura Beta', 2)]
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [JS_BASE_DOS_DISPOSITIVOS, js_conector_carpetas([])]
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, guiones)
        try:
            ev = lambda expresion: evaluar_o_nada(A, expresion)
            leer = lambda: ev(JS_LEER_BUSCADOR_CARPETAS)
            await ev('window.__latenciaMs = 1; window.__retrasoEventosMs = 5; 0')
            await escribir_carpetas_inventadas(ev, pendientes, novedades)
            # Antes de buscar, el grupo de «Asignatura Beta» de «Por revisar» se había dejado abierto: al vaciar, vuelve así
            await ev('gruposCarpetasAbiertos.add("por-revisar|Asignatura Beta"); location.hash = "#estudios/fuentes"; 0')
            await esperar_hasta(A, '!!document.querySelector("#buscar-carpetas")', 5000)
            await A.esperar(400)
            antes = await leer() or {}

            async def escribir(texto):
                """Vacía el campo y escribe el texto letra a letra, como en el teclado (un evento «input» por letra)."""
                await ev('(c => { c.focus(); c.value = ""; c.dispatchEvent(new Event("input", { bubbles: true })); })(document.querySelector("#buscar-carpetas")); 0')
                for letra in texto:
                    await A.enviar('Input.insertText', text=letra)
                    await A.esperar(40)
                await A.esperar(300)
                return await leer() or {}

            # 1) Mayúsculas y sin tilde: «MATEMATICAS» encuentra lo de «Matemáticas Inventada» por la ruta (la fila ya no la dice)
            matematicas = await escribir('MATEMATICAS')
            comprobar('Buscador (M-07): «MATEMATICAS» (sin tilde, en mayúsculas) encuentra los 3 archivos de «Matemáticas Inventada» por su ruta, y lo dice («3 resultados»)',
                      sorted(matematicas.get('filas', [])) == ['Novedad 1.pdf', 'Por revisar 1.pdf', 'Por revisar 2.pdf']
                      and matematicas.get('resultados') == '3 resultados', json.dumps(matematicas, ensure_ascii=False))
            comprobar('Buscador (M-07): el foco y el cursor se quedan en el campo mientras escribes',
                      matematicas.get('foco') == 'buscar-carpetas' and matematicas.get('cursorAlFinal') is True and matematicas.get('valor') == 'MATEMATICAS',
                      json.dumps(matematicas, ensure_ascii=False))
            comprobar('Buscador (M-07): con las dos tarjetas plegadas, se abren solas las que tienen resultados, sin cambiar lo guardado; '
                      'los grupos con resultados se abren y los demás (y las categorías sin nada) no salen',
                      antes.get('plegadas') == [True, True] and matematicas.get('plegadas') == [False, False] and matematicas.get('guardado') == [None, None]
                      and matematicas.get('grupos') == ['por-revisar|Matemáticas Inventada (abierto)', 'Nuevos|Matemáticas Inventada (abierto)']
                      and matematicas.get('categorias') == ['Nuevos (1 de 1)'], json.dumps([antes, matematicas], ensure_ascii=False))
            comprobar('Buscador (M-07): buscando, el botón dice «Marcar los 2 encontrados como revisados»',
                      antes.get('boton') == 'Marcar los 3 como revisados' and matematicas.get('boton') == 'Marcar los 2 encontrados como revisados',
                      f'{antes.get("boton")} | {matematicas.get("boton")}')

            # Buscando, los números de los títulos dicen lo encontrado y el total, y «Marcar como visto» avisa de que las marca todas
            uno = await escribir('revisar 1')
            comprobar('Buscador (M-07): buscando, los títulos de grupo y de categoría dicen lo encontrado y el total («Matemáticas Inventada (1 de 2)», «Nuevos (1 de 1)»)',
                      uno.get('resumenes') == ['Matemáticas Inventada (1 de 2)'] and matematicas.get('resumenes') == ['Matemáticas Inventada (2 de 2)', 'Matemáticas Inventada (1 de 1)']
                      and antes.get('resumenes') == ['Matemáticas Inventada (2)', 'Asignatura Beta (1)', 'Matemáticas Inventada (1)', 'Asignatura Beta (1)'],
                      json.dumps([antes.get('resumenes'), matematicas.get('resumenes'), uno.get('resumenes')], ensure_ascii=False))
            comprobar('Buscador (M-07): buscando, «Marcar como visto» dice «Marcar todas como vistas» (sigue marcando también las que no salen)',
                      antes.get('vistas') == 'Marcar como visto' and matematicas.get('vistas') == 'Marcar todas como vistas', f'{antes.get("vistas")} | {matematicas.get("vistas")}')

            # 2) Con tilde donde el nombre no la lleva; la tarjeta que se queda sin resultados vuelve a plegarse
            tilde = await escribir('pór revisar 3')
            comprobar('Buscador (M-07): «pór revisar 3» (con una tilde de más) encuentra «Por revisar 3.pdf» («1 resultado»); Novedades, sin resultados, vuelve a plegarse',
                      tilde.get('filas') == ['Por revisar 3.pdf'] and tilde.get('resultados') == '1 resultado' and tilde.get('plegadas') == [False, True]
                      and tilde.get('boton') == 'Marcar el archivo encontrado como revisado', json.dumps(tilde, ensure_ascii=False))
            nada = await escribir('zzz')
            comprobar('Buscador (M-07): sin resultados dice «Ningún resultado», no sale el botón de marcar y las dos tarjetas vuelven a plegarse',
                      nada.get('resultados') == 'Ningún resultado' and nada.get('boton') is None and nada.get('plegadas') == [True, True]
                      and nada.get('guardado') == [None, None], json.dumps(nada, ensure_ascii=False))

            # 3) Si la página se repinta mientras buscas (llega un cambio de datos), la búsqueda sigue y el foco también
            await escribir('matematicas')
            await ev('store.update("novedadesCarpetas", "n-m07-2", { detectadaEl: "2026-11-09T19:30:00.000Z" }).then(() => 0)')
            await A.esperar(700)
            repintada = await leer() or {}
            comprobar('Buscador (M-07): si la página se repinta mientras buscas, la búsqueda, el foco y el cursor siguen',
                      sorted(repintada.get('filas', [])) == ['Novedad 1.pdf', 'Por revisar 1.pdf', 'Por revisar 2.pdf'] and repintada.get('resultados') == '3 resultados'
                      and repintada.get('foco') == 'buscar-carpetas' and repintada.get('cursorAlFinal') is True and repintada.get('valor') == 'matematicas',
                      json.dumps(repintada, ensure_ascii=False))

            # 4) Al vaciar el campo, todo vuelve a como estaba: tarjetas plegadas. Desde la v30, al volver a plegarse una
            #    tarjeta lo de dentro se cierra y se olvida, también el grupo que se dejó abierto a mano antes de buscar (con
            #    la tarjeta abierta por el usuario, el grupo sí vuelve abierto: probar_carpetas_desplegables_dentro)
            vacio = await escribir('')
            comprobar('Buscador (M-07): al vaciar el campo todo vuelve a como estaba (tarjetas plegadas, ningún archivo oculto, '
                      'los números y «Marcar como visto») y lo guardado no cambia; al plegarse, los grupos de dentro se cierran (v30)',
                      vacio.get('resultados') == '' and vacio.get('plegadas') == [True, True] and vacio.get('guardado') == [None, None]
                      and vacio.get('grupos') == [g.replace(' (abierto)', '') for g in antes.get('grupos', [])]
                      and 'por-revisar|Asignatura Beta (abierto)' in antes.get('grupos', [])
                      and vacio.get('ocultas') == 0 and vacio.get('boton') == 'Marcar los 3 como revisados'
                      and vacio.get('categorias') == ['Nuevos (1)', 'Modificados (1)'] and vacio.get('resumenes') == antes.get('resumenes')
                      and vacio.get('vistas') == 'Marcar como visto', json.dumps([antes, vacio], ensure_ascii=False))

            # 5) «Marcar los 2 encontrados» marca solo esos; «Deshacer» devuelve solo esos
            await escribir('matematicas')
            revisados = '(async () => (await store.list("pendientesCarpetas")).filter(p => p.revisadoEl).map(p => p.id).sort())()'
            await ev('document.querySelector("[data-accion=marcar-todos-carpetas]").click(); 0')
            await A.esperar(700)
            marcados = await ev(revisados)
            await ev('document.querySelector("#notificacion-accion").click(); 0')
            await A.esperar(700)
            deshechos = await ev(revisados)
            comprobar('Buscador (M-07): «Marcar los 2 encontrados» marca solo esos (no «Por revisar 3») y «Deshacer» los devuelve',
                      marcados == ['p-m07-1', 'p-m07-2'] and deshechos == [], f'{marcados} {deshechos}')

            # 6) Sin carpeta del aula, no sale el buscador
            await ev('guardarAjuste({ carpetaAula: null }).then(() => programarRepintado())')
            await A.esperar(700)
            comprobar('Buscador (M-07): sin carpeta del aula, no sale', await ev('!document.querySelector("#buscar-carpetas")') is True)
            errores = [e for e in errores_canvas(A) if 'No se han podido leer las carpetas' not in str(e)]
            comprobar('Buscador (M-07): sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await conexion_a.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


# Recibe [(idArchivo, nombre, ruta, modificado, faltaDesde o None)]; devuelve los documentos de la foto inventada, uno
# por asignatura (la primera carpeta de la ruta), como los guarda guardarFotoCarpetas (M-07, paso 6)
def foto_inventada_m07(archivos):
    documentos = {}
    for id_archivo, nombre, ruta, modificado, falta in archivos:
        asignatura = ruta.split('/')[0] if '/' in ruta else '(raíz)'
        documento = documentos.setdefault(asignatura, {'id': asignatura, 'archivos': {}})
        documento['archivos'][id_archivo] = {'nombre': nombre, 'ruta': ruta, 'modificado': modificado, **({'faltaDesde': falta} if falta else {})}
    return list(documentos.values())


# Por cada fila de las dos tarjetas de carpetas: su nombre, su pareja (texto en la primera línea, si es azul y lleva la
# «i») y la línea de la pareja en «Detalles»
JS_LEER_PAREJAS_CARPETAS = '''(() => {
    const azul = (i => (i.style.color = "var(--azul-texto)", getComputedStyle(i).color))(document.body.appendChild(document.createElement("i")));
    return [...document.querySelectorAll("li[data-busqueda]")].map(li => {
      const p = li.querySelector(".pareja-carpetas"), d = li.querySelector(".pareja-carpetas-ruta");
      return { nombre: (li.querySelector(".novedad-carpetas-nombre") || {}).textContent || null, pareja: p ? p.textContent.trim() : null,
        azul: p ? getComputedStyle(p).color === azul && !!p.querySelector("svg circle") : null, detalle: d ? d.textContent : null };
    });
  })()'''


async def probar_carpetas_parejas(nav, url=URL_PANEL, fecha_simulada=None):
    """M-07, paso 6 (todo inventado): las parejas, dos archivos con el mismo nombre y la misma fecha en distinta ruta.
    Un archivo nuevo dice «Posible movimiento de …» si el otro ya no llega (faltaDesde) o ha salido eliminado, y
    «Copia en …» si el otro sigue; el eliminado dice «Posible movimiento a …». En azul con la «i», y la ruta completa
    en «Detalles». Sin pareja: con otra fecha, con dos o más candidatos (no se sabe cuál es) y, para «Posible
    movimiento», si el otro va en una carpeta renombrada o movida. No cambia ningún dato."""
    fecha = '2026-11-03T08:00:00Z'
    nuevo = lambda n, nombre, carpeta, **extra: pendiente_inventado_m07(carpeta, n, '2026-11-09T10:00:00.000Z', nombre=nombre,
                                                                       ruta=f'{carpeta}/Tema/{nombre}', modificado=fecha, **extra)
    pendientes = [nuevo(1, 'Copia.pdf', 'Asignatura Uno'), nuevo(2, 'Movido.pdf', 'Asignatura Uno'),
                  nuevo(3, 'Otra fecha.pdf', 'Asignatura Uno'), nuevo(4, 'Dudoso.pdf', 'Asignatura Uno'),
                  nuevo(5, 'Novedad 20.pdf', 'Asignatura Uno')]   # Mismo nombre y fecha que un archivo de la carpeta movida
    # La carpeta movida: 3 archivos de «Asignatura Cinco/Viejo» a «Asignatura Cinco/Nuevo»; el 20 ya no llegó después
    movida = [novedad_inventada_m07('movido', 'Asignatura Cinco', n, ruta=f'Asignatura Cinco/Nuevo/Novedad {n}.pdf',
                                    rutaAnterior=f'Asignatura Cinco/Viejo/Novedad {n}.pdf', modificado=fecha) for n in (20, 21, 22)]
    novedades = [novedad_inventada_m07('nuevo', 'Asignatura Tres', 1, nombre='De eliminado.pdf', ruta='Asignatura Tres/Tema/De eliminado.pdf', modificado=fecha),
                 novedad_inventada_m07('eliminado', 'Asignatura Cuatro', 2, nombre='De eliminado.pdf', ruta='Asignatura Cuatro/Tema/De eliminado.pdf', modificado=fecha),
                 *movida]
    foto = foto_inventada_m07(
        [(p['idArchivo'], p['nombre'], p['ruta'], p['modificado'], None) for p in pendientes]
        + [('ID-NOV-M07-1', 'De eliminado.pdf', 'Asignatura Tres/Tema/De eliminado.pdf', fecha, None),
           ('GEMELO-COPIA', 'Copia.pdf', 'Asignatura Dos/Tema/Copia.pdf', fecha, None),                          # Sigue: «Copia en»
           ('GEMELO-MOVIDO', 'Movido.pdf', 'Asignatura Uno/Viejo/Movido.pdf', fecha, '2026-11-08T09:00:00.000Z'),  # Ya no llega (misma principal)
           ('GEMELO-FECHA', 'Otra fecha.pdf', 'Asignatura Dos/Tema/Otra fecha.pdf', '2026-10-01T08:00:00Z', None),  # Otra fecha
           ('GEMELO-DUDOSO-1', 'Dudoso.pdf', 'Asignatura Dos/Tema/Dudoso.pdf', fecha, None),                      # Dos candidatos
           ('GEMELO-DUDOSO-2', 'Dudoso.pdf', 'Asignatura Seis/Tema/Dudoso.pdf', fecha, '2026-11-08T09:00:00.000Z'),
           ('ID-NOV-M07-20', 'Novedad 20.pdf', 'Asignatura Cinco/Nuevo/Novedad 20.pdf', fecha, '2026-11-08T09:00:00.000Z'),
           ('ID-NOV-M07-21', 'Novedad 21.pdf', 'Asignatura Cinco/Nuevo/Novedad 21.pdf', fecha, None),
           ('ID-NOV-M07-22', 'Novedad 22.pdf', 'Asignatura Cinco/Nuevo/Novedad 22.pdf', fecha, None)])
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [JS_BASE_DOS_DISPOSITIVOS, js_conector_carpetas([])]
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, guiones)
        try:
            ev = lambda expresion: evaluar_o_nada(A, expresion)
            await ev('window.__latenciaMs = 1; window.__retrasoEventosMs = 5; 0')
            await escribir_carpetas_inventadas(ev, pendientes, novedades)
            for documento in foto:
                await ev(f'store.set("snapshotCarpetas", {json.dumps(documento["id"])}, {json.dumps(documento, ensure_ascii=False)})')
            datos = 'Promise.all(["snapshotCarpetas", "pendientesCarpetas", "novedadesCarpetas"].map(c => store.list(c))).then(l => JSON.stringify(l))'
            antes = await ev(datos)
            await ev('location.hash = "#estudios/fuentes"; 0')
            await esperar_hasta(A, '!!document.querySelector("[data-plegable=por-revisar-carpetas]")', 5000)
            await A.esperar(400)
            for clave in ('por-revisar-carpetas', 'novedades-carpetas'):
                await ev(f'abrirTarjetaQueContiene({js_tarjeta(clave)}.querySelector(".tarjeta-cabecera")); 0')
            await ev(JS_ABRIR_GRUPOS_CARPETAS)
            await ev(JS_ABRIR_DETALLES_CARPETAS)
            await A.esperar(300)
            filas = {f['nombre']: f for f in await ev(JS_LEER_PAREJAS_CARPETAS) or [] if f['nombre']}
            pareja = lambda nombre: (filas.get(nombre) or {}).get('pareja')
            detalle = lambda nombre: (filas.get(nombre) or {}).get('detalle')
            eliminado = next((f for f in await ev(JS_LEER_PAREJAS_CARPETAS) or [] if f['nombre'] == 'De eliminado.pdf' and f['pareja'] and ' a ' in f['pareja']), {})
            texto = json.dumps(filas, ensure_ascii=False)[:900]

            # 1) «Posible movimiento de»: el otro ya no llega (faltaDesde) o ha salido eliminado
            comprobar('Parejas (M-07): si el otro ya no llega, «Posible movimiento de <su carpeta>» (en la misma carpeta principal, sin repetirla: '
                      '«Viejo»), y la ruta completa en «Detalles»',
                      pareja('Movido.pdf') == 'Posible movimiento de Viejo'
                      and detalle('Movido.pdf') == 'Posible movimiento de: Asignatura Uno/Viejo/Movido.pdf', texto)
            nuevo_de_eliminado = next((f for f in await ev(JS_LEER_PAREJAS_CARPETAS) or [] if f['nombre'] == 'De eliminado.pdf' and f['pareja'] and ' de ' in f['pareja']), {})
            comprobar('Parejas (M-07): si el otro ha salido eliminado, el nuevo dice «Posible movimiento de …» y el eliminado «Posible movimiento a …»',
                      nuevo_de_eliminado.get('pareja') == 'Posible movimiento de Asignatura Cuatro/Tema'
                      and eliminado.get('pareja') == 'Posible movimiento a Asignatura Tres/Tema'
                      and eliminado.get('detalle') == 'Posible movimiento a: Asignatura Tres/Tema/De eliminado.pdf', f'{nuevo_de_eliminado} {eliminado}')

            # 2) «Copia en»: el otro sigue en la carpeta; en azul y con la «i»
            comprobar('Parejas (M-07): si el otro sigue en la carpeta, «Copia en <su carpeta>» (en otra carpeta principal, la ruta entera), en azul y con la «i»',
                      pareja('Copia.pdf') == 'Copia en Asignatura Dos/Tema' and detalle('Copia.pdf') == 'Copia en: Asignatura Dos/Tema/Copia.pdf'
                      and (filas.get('Copia.pdf') or {}).get('azul') is True and (filas.get('Movido.pdf') or {}).get('azul') is True, texto)

            # 3) Sin pareja: otra fecha, dos candidatos, o el otro va en una carpeta movida
            comprobar('Parejas (M-07): con otra fecha no hay pareja', 'Otra fecha.pdf' in filas and pareja('Otra fecha.pdf') is None, texto)
            comprobar('Parejas (M-07): con dos candidatos del mismo nombre y fecha no hay ninguna pareja (no se sabe cuál es)',
                      'Dudoso.pdf' in filas and pareja('Dudoso.pdf') is None and detalle('Dudoso.pdf') is None, texto)
            comprobar('Parejas (M-07): si el otro va en una carpeta renombrada o movida, no hay «Posible movimiento de»',
                      'Novedad 20.pdf' in filas and pareja('Novedad 20.pdf') is None
                      and await ev('[...document.querySelectorAll(".novedad-carpetas .chip")].some(c => c.textContent === "carpeta")') is True, texto)

            # 4) No cambia ningún dato
            despues = await ev(datos)
            comprobar('Parejas (M-07): pintar las parejas no cambia la foto, lo por revisar ni las novedades', antes is not None and antes == despues)
            errores = [e for e in errores_canvas(A) if 'No se han podido leer las carpetas' not in str(e)]
            comprobar('Parejas (M-07): sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await conexion_a.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)

async def probar_etapa_6b(nav, url=URL_PANEL, fecha_simulada=None):
    base, conector = await leer_simulados_6b(nav)
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    abiertas = []
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)

        async def nueva(con_mcp=True):
            guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [base, conector]
            if not con_mcp:
                guiones.append('window.__sinMcp = true;')
            pestana, conexion, contexto = await abrir_pestana_aislada(navegador_cdp, url + '#hoy', guiones)
            abiertas.append((pestana, conexion, contexto))
            await esperar_panel_listo(pestana, url)
            return pestana

        async def motivo(p):
            return await p.evaluar('fuentes.estado().then(e => e.excel)') or {}

        async def llamadas(p):
            return await p.evaluar('window.__mcp.llamadas') or []

        def en(lista, posicion):
            """El elemento de la lista o {} (así una comprobación que falla no corta la batería)."""
            return lista[posicion] if lista and len(lista) > posicion else {}

        # Escenario 1: sin nombre de fichero
        A = await nueva()
        await esperar_hasta(A, 'fuentes.estado().then(e => !!(e.excel.motivo || "").includes("nombre del fichero"))', 5000)
        e = await motivo(A)
        comprobar('6b · sin nombre: Excel no disponible y dice qué falta', not e.get('disponible') and 'nombre del fichero' in (e.get('motivo') or ''), json.dumps(e, ensure_ascii=False))
        r = await A.evaluar('fuentes.leerExcel({})') or {}
        comprobar('6b · leerExcel sin nombre devuelve ok:false y no llama al conector', not r.get('ok') and len(await llamadas(A)) == 0)

        # Escenario 2: lectura normal
        await A.evaluar('guardarAjuste({ nombreExcel: "Espacio de prueba 2026" })')
        e = await motivo(A)
        comprobar('6b · con nombre: Excel disponible', e.get('disponible') is True)
        r = await A.evaluar('fuentes.leerExcel({})') or {}
        filas = r.get('filas') or []
        comprobar('6b · lee la Agenda: ok', r.get('ok'), json.dumps(r, ensure_ascii=False))
        comprobar('6b · 4 filas válidas (la cabecera, las vacías y las fórmulas no cuentan)', len(filas) == 4, json.dumps(filas, ensure_ascii=False))
        comprobar('6b · fecha dd/mm/aaaa → ISO', en(filas, 0).get('fecha') == '2026-11-03' and en(filas, 1).get('fecha') == '2026-11-13')
        comprobar('6b · la fila sin fecha se conserva con fecha null', en(filas, 3).get('titulo') == 'Fila sin fecha' and 'fecha' in en(filas, 3) and en(filas, 3)['fecha'] is None)
        hechas = await llamadas(A)
        primera, segunda = en(hechas, 0), en(hechas, 1)
        comprobar('6b · busca con sharepoint_search y fileType xlsx', primera.get('herramienta') == 'sharepoint_search'
                  and primera.get('entrada', {}).get('fileType') == 'xlsx' and primera.get('entrada', {}).get('query') == 'Espacio de prueba 2026')
        comprobar('6b · elige el fichero cuyo nombre coincide (no el primero)', segunda.get('entrada', {}).get('uri') == 'file:///b!x/ID1', json.dumps(segunda, ensure_ascii=False))
        comprobar('6b · lee SOLO la hoja 2 (startPage = endPage = 2)', segunda.get('herramienta') == 'read_resource'
                  and segunda.get('entrada', {}).get('startPage') == 2 and segunda.get('entrada', {}).get('endPage') == 2)
        # Como en prueba_6b.js (every de una lista vacía es true)
        comprobar('6b · solo usa herramientas de lectura', all(l.get('herramienta') in ('sharepoint_search', 'read_resource') for l in hechas))
        await A.evaluar('fuentes.leerExcel({})')
        n = await A.evaluar('window.__mcp.llamadas.filter(l => l.herramienta === "sharepoint_search").length')
        # Desde el arreglo B (4 nov) se busca en cada lectura: la fecha de guardado del Excel cambia cada vez
        comprobar('6b · la segunda lectura vuelve a buscar el fichero (para saber cuándo se guardó)', n == 2, str(n))

        # Escenario 3: sincronizar de verdad
        antes = await A.evaluar('store.list("tasks").then(l => l.length)')
        resumen = await A.evaluar('leerYSincronizar(FUENTE_EXCEL, {})')
        despues = await A.evaluar('store.list("tasks").then(l => l.length)')
        comprobar('6b · leerYSincronizar con el conector crea tareas', bool(resumen) and despues > antes, f'{antes} → {despues}')

        # Escenario 4: cosas que salen mal
        await A.evaluar('window.__mcp.hoja = "Workbook: x\\n## Sheet: Prácticas — 3 rows × 2 columns (A1:B3)\\na\\tb"; 0')
        r = await A.evaluar('fuentes.leerExcel({})') or {}
        comprobar('6b · si la hoja no es Agenda, no se lee y se explica', not r.get('ok') and 'no es «Agenda»' in (r.get('motivo') or ''), json.dumps(r, ensure_ascii=False))
        await A.evaluar('window.__mcp.hoja = null; window.__mcp.fallos = [{ code: "needs_reauth" }]; 0')
        r = await A.evaluar('fuentes.leerExcel({})') or {}
        comprobar('6b · needs_reauth → pide reconectar', not r.get('ok') and 'volver a conectar' in (r.get('motivo') or ''), json.dumps(r, ensure_ascii=False))
        await A.evaluar('window.__mcp.fallos = [{ code: "server_unavailable", retryable: true, retryAfterMs: 20 }]; window.__mcp.llamadas = []; 0')
        r = await A.evaluar('fuentes.leerExcel({})') or {}
        reintentos = len(await llamadas(A))
        comprobar('6b · un fallo pasajero se reintenta una vez y sale bien (busca, reintenta, lee)', r.get('ok') and reintentos == 3, f'{r.get("ok")} {reintentos}')
        await A.evaluar('window.__mcp.fallos = [{ code: "server_unavailable", retryable: true, retryAfterMs: 20 }, { code: "server_unavailable", retryable: true, retryAfterMs: 20 }]; window.__mcp.llamadas = []; 0')
        r = await A.evaluar('fuentes.leerExcel({})') or {}
        comprobar('6b · si falla dos veces, no sigue (un solo reintento) y avisa', not r.get('ok') and len(await llamadas(A)) == 2
                  and 'no responde' in (r.get('motivo') or ''), json.dumps(r, ensure_ascii=False))
        await A.evaluar('window.__mcp.fallos = [{ code: "tool_error", message: "Archivo bloqueado" }]; 0')
        r = await A.evaluar('fuentes.leerExcel({})') or {}
        comprobar('6b · tool_error enseña lo que dijo el conector', not r.get('ok') and 'Archivo bloqueado' in (r.get('motivo') or ''), r.get('motivo'))
        await A.evaluar('window.__mcp.buscar = "vacio"; guardarAjuste({ nombreExcel: "No existe" }); 0')
        await A.evaluar('leerAjustes().then(() => 0)')
        r = await A.evaluar('fuentes.leerExcel({})') or {}
        comprobar('6b · si no encuentra el fichero lo dice', not r.get('ok') and 'No he encontrado ese fichero' in (r.get('motivo') or ''), json.dumps(r, ensure_ascii=False))
        await A.evaluar('(async () => { window.__mcp.buscar = null; window.__mcp.llamadas = []; await guardarAjuste({ nombreExcel: "file:///b!directo/IDX" }); })()')
        r = await A.evaluar('fuentes.leerExcel({})') or {}
        directa = [l.get('herramienta') for l in await llamadas(A)]
        comprobar('6b · si el ajuste ya es una dirección file:///, no busca', r.get('ok') and directa == ['read_resource'], json.dumps(directa))

        # Escenario 5: texto pegado sigue funcionando
        await A.evaluar('window.__mcp.llamadas = []; 0')
        r = await A.evaluar('fuentes.leerExcel({ texto: "Matemáticas\\tPegado a mano\\t05/11/2026" })') or {}
        comprobar('6b · con texto pegado lee el texto y no llama al conector', r.get('ok') and len(r.get('filas') or []) == 1 and len(await llamadas(A)) == 0)

        # Escenario 6: Ajustes
        await A.evaluar('location.hash = "#ajustes/fuentes"')
        await esperar_hasta(A, '!!document.querySelector("#nombre-excel")', 5000)
        comprobar('6b · el campo del nombre existe en Ajustes › Fuentes y copias', await A.evaluar('document.querySelectorAll("#nombre-excel").length') == 1)
        await A.evaluar('guardarAjuste({ enlaces: { aula: "https://ejemplo.org/aula" } })')
        await A.esperar(400)
        # Como fill() y click() de Playwright: escribir en el campo y pulsar «Guardar»
        await A.evaluar('(c => { if (c) { c.value = "  Mi libro de prueba  "; c.dispatchEvent(new Event("input", { bubbles: true })); } })(document.querySelector("#nombre-excel"))')
        await A.evaluar('document.querySelector("#form-enlaces button[type=submit]")?.click()')
        await A.esperar(300)
        comprobar('6b · guardar el formulario guarda el nombre (sin espacios sobrantes)', await A.evaluar('leerAjustes().then(a => a.nombreExcel)') == 'Mi libro de prueba')
        # Desde I-07 el formulario solo guarda lo que cambias: los enlaces que había siguen ahí
        comprobar('6b · los enlaces siguen guardándose', await A.evaluar('leerAjustes().then(a => (a.enlaces || {}).aula === "https://ejemplo.org/aula")'))

        # Escenario 7: sin conector (fuera de claude.ai o sin permiso)
        B = await nueva(con_mcp=False)
        await B.esperar(400)
        e = await motivo(B)
        comprobar('6b · sin mcp sigue el adaptador manual', not e.get('disponible') and 'Sin conector' in (e.get('motivo') or ''), json.dumps(e, ensure_ascii=False))
        r = await B.evaluar('fuentes.leerExcel({ texto: "Matemáticas\\tA mano\\t05/11/2026" })') or {}
        comprobar('6b · y lo pegado a mano se lee', r.get('ok') and len(r.get('filas') or []) == 1)

        errores = []
        for pestana, _, _ in abiertas:
            await pestana.evaluar('0')  # Recoge los avisos que aún no se han leído
            errores += pestana.errores_js + [m for m in pestana.errores_consola if not any(p in m for p in ERRORES_CONSOLA_PERMITIDOS_6B)]
        comprobar('6b · sin errores en la consola', not errores, json.dumps(errores, ensure_ascii=False))
        for _, conexion, contexto in abiertas:
            await conexion.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


# ---------------------------------------------------------------------------
# Lector de prácticas: solo la fila del usuario (conector de Microsoft 365 simulado)
# Es prueba_practicas.js (Playwright) pasada a esta batería, con las mismas comprobaciones. La base simulada
# (base_simulada.js) y las hojas y el conector simulados (dentro de prueba_practicas.js) se leen de esos
# ficheros al empezar: si cambian allí, esta prueba usa lo nuevo. Todavía no se sincroniza nada.
# ---------------------------------------------------------------------------

FICHERO_PRUEBA_PRACTICAS = os.path.join(RAIZ_PROYECTO, 'pruebas', 'prueba_practicas.js')
ERRORES_CONSOLA_PERMITIDOS_PRACTICAS = ['ERR_TUNNEL']  # Como en prueba_practicas.js


async def leer_simulados_practicas(nav):
    """Devuelve (conector simulado, nombres ajenos), sacados de prueba_practicas.js. El trozo que va de
    «const NOMBRES_AJENOS» a «const conector = `…`;» (las hojas, las filas y el conector) lo evalúa Chrome tal cual."""
    with open(FICHERO_PRUEBA_PRACTICAS, encoding='utf-8') as fichero:
        encontrado = re.search(r'(const NOMBRES_AJENOS = .*?\nconst conector = `.*?`;)', fichero.read(), re.S)
    if not encontrado:
        sys.exit('prueba_practicas.js ha cambiado: no encuentro de «const NOMBRES_AJENOS» a «const conector = `…`;».')
    simulados = await nav.evaluar(f'(() => {{ {encontrado.group(1)}; return {{ conector, nombresAjenos: NOMBRES_AJENOS }}; }})()')
    return simulados['conector'], simulados['nombresAjenos']


# Lee las prácticas; si fuentes.leerPracticas no existe (código anterior al lector), devuelve el error en vez de parar
JS_LEER_PRACTICAS = '(async () => { try { return await fuentes.leerPracticas(); } catch (e) { return { ok: false, error: String(e) }; } })()'
# «Sincronizar ahora» con el conector; devuelve el texto del aviso
JS_SINCRONIZAR_EXCEL = 'leerYSincronizar(FUENTE_EXCEL, {}).then(() => document.querySelector("#notificacion-texto")?.textContent || "")'
# Las tareas que son prácticas, ordenadas para poder compararlas
JS_PRACTICAS_GUARDADAS = 'store.list("tasks").then(l => l.filter(t => t.hojaOrigen === "practicas").sort((a, b) => a.id.localeCompare(b.id)))'


async def probar_lector_practicas(nav, url=URL_PANEL, fecha_simulada=None):
    base = await leer_base_simulada(nav)
    conector, nombres_ajenos = await leer_simulados_practicas(nav)
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    abiertas = []
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)

        async def nueva(con_mcp=True):
            guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [base, conector]
            if not con_mcp:
                guiones.append('window.__sinMcp = true;')
            pestana, conexion, contexto = await abrir_pestana_aislada(navegador_cdp, url + '#hoy', guiones)
            abiertas.append((pestana, conexion, contexto))
            await esperar_panel_listo(pestana, url)
            return pestana

        def de(practicas, asignatura):
            return [p for p in practicas if p.get('asignatura') == asignatura]

        def en(lista, posicion):
            """El elemento de la lista o {} (así una comprobación que falla no corta la batería)."""
            return lista[posicion] if len(lista) > posicion else {}

        # Sin nombres guardados
        A = await nueva()
        await esperar_hasta(A, 'fuentes.estado().then(e => !!(e.excel.motivo || "").includes("nombre del fichero"))', 8000)
        r = await A.evaluar(JS_LEER_PRACTICAS)
        comprobar('Prácticas · sin nombre del fichero: ok false y lo explica', not r.get('ok') and 'nombre del fichero' in (r.get('motivo') or ''), json.dumps(r, ensure_ascii=False))
        await A.evaluar('guardarAjuste({ nombreExcel: "Libro de prueba" })')
        r = await A.evaluar(JS_LEER_PRACTICAS)
        comprobar('Prácticas · sin tu nombre: ok false y lo explica, sin llamar al conector', not r.get('ok') and re.search('Tu nombre|tu nombre', r.get('motivo') or '')
                  and await A.evaluar('window.__mcp.llamadas.length') == 0, json.dumps(r, ensure_ascii=False))

        # Lectura de tu fila (tu nombre en otro orden y sin coma)
        await A.evaluar('guardarAjuste({ nombreAlumnoExcel: "Mio Usuario Prueba" })')
        r = await A.evaluar(JS_LEER_PRACTICAS)
        practicas = r.get('practicas') or []
        comprobar('Prácticas · lee con tu nombre en otro orden', r.get('ok'), json.dumps(r, ensure_ascii=False))
        comprobar('Prácticas · 3 por hoja (6 en total): se saltan las de relleno de 2033 y 2034', len(practicas) == 6, str(len(practicas)))
        lm, pr = de(practicas, 'Lengua y Literatura'), de(practicas, 'Matemáticas')
        comprobar('Prácticas · asignatura según la hoja (3 = Lengua y Literatura, 4 = Matemáticas)', len(lm) == 3 and len(pr) == 3)
        comprobar('Prácticas · título, código y fecha ISO (también con día de una cifra y sin espacio antes del guion)',
                  en(lm, 0).get('titulo') == 'Práctica 01_01_01' and en(lm, 0).get('codigo') == '01_01_01' and en(lm, 0).get('fecha') == '2026-10-07'
                  and en(lm, 1).get('fecha') == '2026-11-09' and en(lm, 2).get('titulo') == 'Práctica 01_01_03' and en(lm, 2).get('fecha') == '2026-11-16',
                  json.dumps(lm, ensure_ascii=False))
        comprobar('Prácticas · «La he terminado» = hecha; otro texto = pendiente con su texto',
                  en(lm, 0).get('hecha') is True and en(lm, 1).get('hecha') is False and en(lm, 1).get('texto') == 'La estoy terminando'
                  and en(lm, 2).get('texto') == 'No he empezado')
        comprobar('Prácticas · corregida según la celda de al lado (con nombre = sí, vacía = no)',
                  en(lm, 0).get('corregida') is True and en(lm, 1).get('corregida') is False and en(pr, 0).get('corregida') is False and en(pr, 1).get('corregida') is True)
        # Como JSON.stringify en prueba_practicas.js (sin escapar las tildes)
        texto = json.dumps(r, ensure_ascii=False)
        comprobar('Prácticas · ningún nombre de compañero ni de revisor sale en el resultado', all(n not in texto for n in nombres_ajenos), texto[:200])
        comprobar('Prácticas · el resultado no incluye tu propio nombre', 'Usuario Prueba Mio' not in texto)
        llamadas = await A.evaluar('window.__mcp.llamadas') or []
        lecturas = [l for l in llamadas if l.get('herramienta') == 'read_resource']
        comprobar('Prácticas · solo lee las hojas 3 y 4, una a una', len(lecturas) == 2 and all(l['entrada'].get('startPage') == l['entrada'].get('endPage') for l in lecturas)
                  and sorted(l['entrada'].get('startPage') for l in lecturas) == [3, 4], json.dumps(lecturas, ensure_ascii=False))
        comprobar('Prácticas · solo usa herramientas de lectura', all(l.get('herramienta') in ('sharepoint_search', 'read_resource') for l in llamadas))
        await A.evaluar('0')  # Recoge los mensajes de la consola que aún no se han leído
        comprobar('Prácticas · la consola no contiene nombres de compañeros', all(n not in c for n in nombres_ajenos for c in A.consola))

        # Cosas que salen mal
        await A.evaluar('guardarAjuste({ nombreAlumnoExcel: "Alguien Que No Está" })')
        r = await A.evaluar(JS_LEER_PRACTICAS)
        comprobar('Prácticas · si tu nombre no está, lo dice por hoja y no devuelve nada', not r.get('ok') and 'No encuentro tu nombre' in (r.get('motivo') or '')
                  and len(r.get('practicas') or []) == 0 and 'practicas' in r, json.dumps(r, ensure_ascii=False))
        await A.evaluar('(async () => { await guardarAjuste({ nombreAlumnoExcel: "Usuario Prueba Mio" }); window.__mcp.hojas[3] = "## Sheet: Agenda — 3 rows × 2 columns (A1:B3)\\na\\tb"; })()')
        r = await A.evaluar(JS_LEER_PRACTICAS)
        avisos = r.get('avisos') or []
        comprobar('Prácticas · si una hoja no es de prácticas, se lee la otra y se avisa', r.get('ok') and len(r.get('practicas') or []) == 3 and len(avisos) == 1
                  and 'no es de prácticas' in avisos[0], json.dumps(r, ensure_ascii=False))

        # Ajustes
        await A.evaluar('location.hash = "#ajustes/fuentes"')
        await esperar_hasta(A, '!!document.querySelector("#nombre-alumno-excel")', 5000)
        comprobar('Prácticas · el campo «Tu nombre en el Excel» existe', await A.evaluar('document.querySelectorAll("#nombre-alumno-excel").length') == 1)
        # Como fill() y click() de Playwright: escribir en el campo y pulsar «Guardar»
        await A.evaluar('(c => { if (c) { c.value = "  Otro Nombre Prueba  "; c.dispatchEvent(new Event("input", { bubbles: true })); } })(document.querySelector("#nombre-alumno-excel"))')
        await A.evaluar('document.querySelector("#form-enlaces button[type=submit]")?.click()')
        # Se espera a que la escritura termine (Ajustes se guarda campo a campo, con una cola): con una espera fija de
        # 300 ms, si la escritura tardaba algo más, se leía el valor de antes y la comprobación fallaba sin motivo
        await esperar_hasta(A, 'leerAjustes().then(a => a.nombreAlumnoExcel === "Otro Nombre Prueba")', ESPERA_GUARDADO_AJUSTE_MS)
        comprobar('Prácticas · se guarda sin espacios sobrantes', await A.evaluar('leerAjustes().then(a => a.nombreAlumnoExcel)') == 'Otro Nombre Prueba')
        comprobar('Prácticas · y el nombre del fichero sigue guardado', await A.evaluar('leerAjustes().then(a => a.nombreExcel)') == 'Libro de prueba')

        # Sin conector (fuera de claude.ai o sin permiso)
        B = await nueva(con_mcp=False)
        await B.esperar(800)
        r = await B.evaluar(JS_LEER_PRACTICAS)
        comprobar('Prácticas · sin conector: ok false y lo explica', not r.get('ok') and 'Sin conector' in (r.get('motivo') or ''), json.dumps(r, ensure_ascii=False))

        # «Sincronizar ahora» con el conector: después de la Agenda se leen también las prácticas (pestaña nueva)
        C = await nueva()
        await C.evaluar('guardarAjuste({ nombreExcel: "Libro de prueba" })')
        await C.evaluar(JS_SINCRONIZAR_EXCEL)
        paginas = await C.evaluar('window.__mcp.llamadas.filter(l => l.herramienta === "read_resource").map(l => l.entrada.startPage)')
        comprobar('Prácticas · sincronizar sin tu nombre en el Excel: lee la Agenda y no las prácticas', paginas == [2], str(paginas))
        await C.evaluar('guardarAjuste({ nombreAlumnoExcel: "Usuario Prueba Mio" })')
        aviso = await C.evaluar(JS_SINCRONIZAR_EXCEL) or ''
        creadas = await C.evaluar(JS_PRACTICAS_GUARDADAS) or []
        comprobar('Prácticas · sincronizar con tu nombre: tras la Agenda lee las prácticas y crea sus tareas, aunque la Agenda falle',
                  len(creadas) == 6 and 'Prácticas: 6 importadas' in aviso and 'Agenda' in aviso, aviso)
        de_lm = lambda lista: [t for t in lista if t.get('asignaturaEnFuente') == 'Lengua y Literatura']
        await C.evaluar('window.__mcp.hojas[3] = "## Sheet: Agenda — 3 rows × 2 columns (A1:B3)\\na\\tb"; 0')
        aviso = await C.evaluar(JS_SINCRONIZAR_EXCEL) or ''
        despues = await C.evaluar(JS_PRACTICAS_GUARDADAS) or []
        guardado = await C.evaluar('leerAjustes().then(a => a.avisoPracticas || "")') or ''
        comprobar('Prácticas · si una hoja falla, la otra se lee igual y no se toca nada de la que falló',
                  len(de_lm(creadas)) == 3 and de_lm(despues) == de_lm(creadas) and 'no es de prácticas' in aviso and 'no es de prácticas' in guardado, aviso)
        await C.evaluar('window.__mcp.hojas[4] = window.__mcp.hojas[3]; 0')
        aviso = await C.evaluar(JS_SINCRONIZAR_EXCEL) or ''
        guardado = await C.evaluar('leerAjustes().then(a => a.avisoPracticas || "")') or ''
        comprobar('Prácticas · si fallan las dos, no se toca nada, se avisa y el motivo queda guardado',
                  await C.evaluar(JS_PRACTICAS_GUARDADAS) == despues and aviso.count('no es de prácticas') == 2 and guardado.count('no es de prácticas') == 2, aviso)
        datos = json.dumps(await C.evaluar('leerTodasLasColecciones()'), ensure_ascii=False)
        comprobar('Prácticas · al sincronizar, ningún nombre de compañero en la consola ni en los datos',
                  all(n not in c for n in nombres_ajenos for c in C.consola) and not any(n in datos for n in nombres_ajenos))

        errores = []
        for pestana, _, _ in abiertas:
            await pestana.evaluar('0')
            errores += pestana.errores_js + [m for m in pestana.errores_consola if not any(p in m for p in ERRORES_CONSOLA_PERMITIDOS_PRACTICAS)]
        comprobar('Prácticas · sin errores en la consola', not errores, json.dumps(errores, ensure_ascii=False))
        for _, conexion, contexto in abiertas:
            await conexion.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


JS_LEER_DESPLEGABLES_CARPETAS = '''(() => {
    const tarjeta = document.querySelector('[data-plegable="por-revisar-carpetas"]');
    const grupos = [...tarjeta.querySelectorAll("details.grupo-carpetas")].map(g => g.dataset.grupoCarpetas + (g.open ? " (abierto)" : "") + (g.hidden ? " (oculto)" : ""));
    return { plegada: tarjeta.classList.contains("tarjeta-plegada"), grupos,
      detallesAbiertos: [...tarjeta.querySelectorAll("details.detalle-carpetas[open]")].map(d => d.dataset.detalleCarpetas),
      gruposRecordados: [...gruposCarpetasAbiertos].filter(c => c.startsWith("por-revisar|")).sort(),
      detallesRecordados: [...detallesCarpetasAbiertos].sort() };
})()'''


async def probar_carpetas_desplegables_dentro(nav, url=URL_PANEL, fecha_simulada=None):
    """v30 (todo inventado): al plegar «Por revisar» o cerrar uno de sus grupos, lo de dentro (grupos y «Detalles») se
    cierra y se olvida (un repintado no lo vuelve a abrir); al volver a abrirlo sale cerrado. Con una búsqueda escrita,
    al abrir la tarjeta con su flecha manda la búsqueda: los grupos con resultados se abren. Plegada, la cabecera dice
    el número solo en el contador: «Hay archivos sin revisar»."""
    pendientes = [pendiente_inventado_m07('Matemáticas Inventada', 1, '2026-11-09T10:00:00.000Z'),
                  pendiente_inventado_m07('Matemáticas Inventada', 2, '2026-11-09T09:00:00.000Z'),
                  pendiente_inventado_m07('Asignatura Beta', 3, '2026-11-09T08:00:00.000Z')]
    grupo_prog, grupo_beta = 'por-revisar|Matemáticas Inventada', 'por-revisar|Asignatura Beta'
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [JS_BASE_DOS_DISPOSITIVOS, js_conector_carpetas([])]
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, guiones)
        try:
            ev = lambda expresion: evaluar_o_nada(A, expresion)
            leer = lambda: ev(JS_LEER_DESPLEGABLES_CARPETAS)
            await ev('window.__latenciaMs = 1; window.__retrasoEventosMs = 5; 0')
            await escribir_carpetas_inventadas(ev, pendientes, [])
            await ev('location.hash = "#estudios/fuentes"; 0')
            await esperar_hasta(A, '!!document.querySelector("[data-plegable=por-revisar-carpetas]")', 5000)
            await A.esperar(400)

            async def pulsar(selector):
                """Pulsa un elemento de «Por revisar» (como con el ratón) y deja que lleguen los eventos toggle."""
                await ev(f'document.querySelector(\'[data-plegable="por-revisar-carpetas"] {selector}\').click(); 0')
                await A.esperar(150)

            async def repintar():
                """Un cambio de datos que repinta la página (no toca los archivos por revisar)."""
                await ev('guardarAjuste({ avisoRecuentoCarpetas: null }).then(() => programarRepintado())')
                await A.esperar(600)

            # 1) Plegada, el número solo en el contador
            plegada = await estado_tarjeta(A, 'por-revisar-carpetas') or {}
            comprobar('Desplegables (v30): «Por revisar» plegada dice «Por revisar 3 Hay archivos sin revisar» (el número no se repite)',
                      plegada.get('cabecera') == 'Por revisar 3 Hay archivos sin revisar', str(plegada.get('cabecera')))

            # 2) Abierta, con un grupo y un «Detalles» abiertos; al plegarla, se cierran y se olvidan; al abrirla, salen cerrados
            await pulsar('.boton-plegar')
            await pulsar(f'details[data-grupo-carpetas="{grupo_prog}"] > summary')
            await pulsar('details[data-detalle-carpetas="pendiente-p-m07-1"] > summary')
            abierto = await leer() or {}
            await pulsar('.boton-plegar')
            plegada = await leer() or {}
            await pulsar('.boton-plegar')
            reabierta = await leer() or {}
            await repintar()
            repintada = await leer() or {}
            comprobar('Desplegables (v30): al plegar «Por revisar», el grupo y el «Detalles» que estaban abiertos se cierran y se olvidan; '
                      'al volver a abrirla salen cerrados, también tras un repintado',
                      abierto.get('gruposRecordados') == [grupo_prog] and abierto.get('detallesAbiertos') == ['pendiente-p-m07-1']
                      and plegada.get('plegada') is True and plegada.get('gruposRecordados') == [] and plegada.get('detallesRecordados') == []
                      and reabierta.get('plegada') is False and reabierta.get('grupos') == [grupo_prog, grupo_beta] and reabierta.get('detallesAbiertos') == []
                      and repintada.get('grupos') == [grupo_prog, grupo_beta] and repintada.get('detallesAbiertos') == [],
                      json.dumps([abierto, plegada, reabierta, repintada], ensure_ascii=False))

            # 3) Al cerrar un grupo, su «Detalles» se cierra y se olvida; al volver a abrir el grupo, sale cerrado
            await pulsar(f'details[data-grupo-carpetas="{grupo_prog}"] > summary')
            await pulsar('details[data-detalle-carpetas="pendiente-p-m07-2"] > summary')
            await pulsar(f'details[data-grupo-carpetas="{grupo_prog}"] > summary')
            cerrado = await leer() or {}
            await repintar()
            await pulsar(f'details[data-grupo-carpetas="{grupo_prog}"] > summary')
            reabierto = await leer() or {}
            comprobar('Desplegables (v30): al cerrar un grupo, su «Detalles» abierto se cierra y se olvida; al volver a abrir el grupo (tras un repintado), sale cerrado',
                      cerrado.get('gruposRecordados') == [] and cerrado.get('detallesRecordados') == [] and cerrado.get('detallesAbiertos') == []
                      and reabierto.get('grupos') == [f'{grupo_prog} (abierto)', grupo_beta] and reabierto.get('detallesAbiertos') == [],
                      json.dumps([cerrado, reabierto], ensure_ascii=False))

            # 4) Con una búsqueda escrita, al plegar y volver a abrir la tarjeta manda la búsqueda: el grupo con resultados se abre
            await ev('(c => { c.focus(); c.value = "beta"; c.dispatchEvent(new Event("input", { bubbles: true })); })(document.querySelector("#buscar-carpetas")); 0')
            await A.esperar(300)
            buscando = await leer() or {}
            await pulsar('.boton-plegar')
            await pulsar('.boton-plegar')
            tras_abrir = await leer() or {}
            comprobar('Desplegables (v30): con «beta» escrito, al plegar y volver a abrir «Por revisar» el grupo con resultados vuelve a salir abierto (y el otro, oculto)',
                      buscando.get('grupos') == [f'{grupo_prog} (oculto)', f'{grupo_beta} (abierto)']
                      and tras_abrir.get('plegada') is False and tras_abrir.get('grupos') == [f'{grupo_prog} (oculto)', f'{grupo_beta} (abierto)'],
                      json.dumps([buscando, tras_abrir], ensure_ascii=False))

            # 5) Con la tarjeta abierta por ti, un grupo que abriste se cierra mientras la búsqueda no lo encuentra y, al
            #    vaciar el campo, vuelve a salir abierto (cerrarlo la búsqueda no lo olvida: solo olvida lo de dentro)
            await ev('(c => { c.value = ""; c.dispatchEvent(new Event("input", { bubbles: true })); })(document.querySelector("#buscar-carpetas")); 0')
            await A.esperar(300)
            await pulsar(f'details[data-grupo-carpetas="{grupo_prog}"] > summary')
            await ev('(c => { c.value = "beta"; c.dispatchEvent(new Event("input", { bubbles: true })); })(document.querySelector("#buscar-carpetas")); 0')
            await A.esperar(300)
            otra = await leer() or {}
            await ev('(c => { c.value = ""; c.dispatchEvent(new Event("input", { bubbles: true })); })(document.querySelector("#buscar-carpetas")); 0')
            await A.esperar(300)
            vacia = await leer() or {}
            comprobar('Desplegables (v30): con la tarjeta abierta, el grupo que abriste se cierra mientras la búsqueda no lo encuentra y, al vaciar el campo, vuelve abierto',
                      otra.get('grupos') == [f'{grupo_prog} (oculto)', f'{grupo_beta} (abierto)'] and otra.get('gruposRecordados') == [grupo_prog]
                      and vacia.get('plegada') is False and vacia.get('grupos') == [f'{grupo_prog} (abierto)', grupo_beta],
                      json.dumps([otra, vacia], ensure_ascii=False))
            errores = [e for e in errores_canvas(A) if 'No se han podido leer las carpetas' not in str(e)]
            comprobar('Desplegables (v30): sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await conexion_a.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


# ---------------------------------------------------------------------------
# M-09 (con I-18): detalle de cada barra de «Entregas por semana» y «Cumplir a tiempo»
# ---------------------------------------------------------------------------

HOY_M09 = '2026-11-18'   # Un miércoles: la semana actual va del 16 al 22 nov. Siempre el mismo (simularHoy)
ASIGNATURA_M09 = 'asignatura-m09'
OTRA_ASIGNATURA_M09 = 'otra-asignatura-m09'


def tarea_m09(id, fecha=None, **datos):
    """Una tarea de Estudios inventada para M-09: entrega evaluable y pendiente de la asignatura inventada, salvo lo que
    se cambie."""
    base = {'id': f'm09-{id}', 'titulo': f'Inventada {id}', 'categoria': 'estudios', 'origen': 'mia', 'asignatura': ASIGNATURA_M09,
            'tipo': 'entrega', 'evaluable': True, 'hecha': False, 'creada': '2026-10-01'}
    if fecha:
        base['fecha'] = fecha
    base.update(datos)
    return base


# Una por cada diferencia entre la gráfica y la lista (ver entrega/PLAN_M-09_I-18.md, «Dónde pueden no cuadrar»)
TAREAS_M09 = [
    tarea_m09('a-tiempo', '2026-11-10', hecha=True, fechaHecha='2026-11-10'),
    tarea_m09('examen-tarde', '2026-11-12', tipo='examen', hecha=True, fechaHecha='2026-11-13'),
    tarea_m09('sin-fecha-hecha', '2026-11-12', hecha=True),
    tarea_m09('vencida', '2026-11-11'),
    tarea_m09('de-tipo-tarea', '2026-11-11', tipo='tarea', evaluable=False),
    tarea_m09('de-tipo-evento', '2026-11-13', tipo='evento', evaluable=False),
    tarea_m09('hecha-antes', '2026-11-20', hecha=True, fechaHecha='2026-11-17'),
    tarea_m09('futura-hecha', '2026-11-25', hecha=True, fechaHecha='2026-11-18'),
    tarea_m09('futura', '2026-11-21'),
    tarea_m09('sola', '2026-11-04', origen='excel', hecha=True, fechaHecha='2026-11-04', autoCompletada=True),
    tarea_m09('sin-fecha'),
    tarea_m09('fuera', '2026-10-20'),
    tarea_m09('otra-asignatura', '2026-11-10', asignatura=OTRA_ASIGNATURA_M09),
    tarea_m09('descartada', '2026-11-10', origen='excel', hecha=True, fechaHecha='2026-11-10', descartada=True, descartadaEl='2026-11-15'),
]
SIN_DESCARTADAS_M09 = [t for t in TAREAS_M09 if not t.get('descartada')]


async def abrir_estudios_m09(navegador_cdp, url, fecha_simulada, ancho=1280, alto=1000, movil=False):
    """Abre una pestaña aislada con las tareas inventadas de M-09 y el día fijo, en Estudios. Devuelve (pestaña,
    conexión, contexto, ev)."""
    guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [JS_BASE_DOS_DISPOSITIVOS]
    A, conexion, contexto = await abrir_pestana_canvas(navegador_cdp, url, guiones)
    ev = lambda expresion: evaluar_o_nada(A, expresion)
    await A.enviar('Emulation.setDeviceMetricsOverride', width=ancho, height=alto, deviceScaleFactor=2 if movil else 1, mobile=movil)
    await ev('window.__latenciaMs = 1; window.__retrasoEventosMs = 5; 0')
    await ev(f'''(async () => {{
        await store.set("asignaturas", "{ASIGNATURA_M09}", {{ id: "{ASIGNATURA_M09}", nombre: "Asignatura inventada", nombreCompleto: "", aliasExcel: [], aliasCanvas: [] }});
        await store.set("asignaturas", "{OTRA_ASIGNATURA_M09}", {{ id: "{OTRA_ASIGNATURA_M09}", nombre: "Otra inventada", nombreCompleto: "", aliasExcel: [], aliasCanvas: [] }});
        for (const tarea of {json.dumps(TAREAS_M09, ensure_ascii=False)}) await store.set("tasks", tarea.id, tarea);
        simularHoy("{HOY_M09}"); location.hash = "#estudios/progreso"; }})()''')
    await esperar_hasta(A, '!!document.querySelector("#titulo-entregas-semana")', 5000)
    await A.esperar(500)
    return A, conexion, contexto, ev


async def cerrar_pestana_m09(navegador_cdp, conexion, contexto):
    await conexion.close()
    await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


def js_columnas(grafica):
    """JavaScript que devuelve las columnas de una gráfica ('entregas' o 'cumplir'): valor, aria-pressed, tabindex, nombre,
    caja y estilos."""
    return f'''[...document.querySelectorAll('[data-columna-grafica][data-grafica="{grafica}"]')].map((c) => {{
        const caja = c.getBoundingClientRect(), estilo = getComputedStyle(c);
        return {{ valor: c.dataset.valor, elegida: c.getAttribute("aria-pressed") === "true", tabindex: c.tabIndex, nombre: c.getAttribute("aria-label"),
          ancho: caja.width, alto: caja.height, x: caja.x + caja.width / 2, y: caja.y + caja.height / 2,
          borde: estilo.borderTopStyle, conBorde: estilo.borderTopStyle !== "none" && !/rgba\\(.*, 0\\)$/.test(estilo.borderTopColor),
          contorno: estilo.outlineStyle, conFoco: c === document.activeElement }};
    }})'''


def js_detalle(grafica):
    """JavaScript que devuelve el detalle de una gráfica: título, texto y las líneas de tareas (título y estado), o el
    texto de «Elige una semana…» si no hay ninguna elegida."""
    return f'''(d => d ? {{ titulo: d.querySelector("h3")?.textContent || null, texto: d.textContent.replace(/\\s+/g, " ").trim(),
        filas: [...d.querySelectorAll(".lista-detalle-grafica > li")].map((li) => ({{ titulo: li.querySelector(".fila-tarea-titulo").textContent,
          estado: li.querySelector(".fila-tarea-detalles > span").textContent }})) }} : null)(document.querySelector("#detalle-{grafica}"))'''


async def probar_detalle_entregas_cuadra(nav, url=URL_PANEL, fecha_simulada=None):
    """M-09 (todo inventado): lo que dice el detalle de cada semana de «Entregas por semana» es lo mismo que cuenta su
    barra, con una tarea por cada diferencia con la lista (I-18): tipo Tarea o Evento, hecha con la fecha límite en otra
    semana, hecha sola por su fecha, sin fecha, fuera de las 5 semanas, descartada y de otra asignatura."""
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        A, conexion, contexto, ev = await abrir_estudios_m09(navegador_cdp, url, fecha_simulada)
        try:
            tareas = json.dumps(SIN_DESCARTADAS_M09, ensure_ascii=False)
            # 1) Para cada semana, el detalle suma lo que dice la barra, y con las tareas que tocan
            semanas = await ev(f'''calcularEntregasPorSemana({tareas}, "{HOY_M09}").map((s) => {{
                const d = detalleEntregasDeLaSemana({tareas}, s.lunes);
                return {{ lunes: s.lunes, barra: [s.hechas, s.pendientes], detalle: [d.hechas.length, d.pendientes.length],
                  hechas: d.hechas.map((t) => t.id), pendientes: d.pendientes.map((t) => t.id), noEntran: d.noEntranPorTipo }}; }})''') or []
            esperado = {
                '2026-11-02': (['m09-sola'], []),
                '2026-11-09': (['m09-a-tiempo', 'm09-examen-tarde', 'm09-sin-fecha-hecha'], ['m09-otra-asignatura', 'm09-de-tipo-tarea', 'm09-vencida']),
                '2026-11-16': (['m09-hecha-antes'], ['m09-futura']),
                '2026-11-23': (['m09-futura-hecha'], []),
                '2026-11-30': ([], []),
            }
            comprobar('Detalle de entregas (M-09): en cada semana, el detalle suma lo mismo que la barra',
                      len(semanas) == 5 and all(s['barra'] == s['detalle'] for s in semanas), json.dumps(semanas, ensure_ascii=False))
            comprobar('Detalle de entregas (M-09): cada semana cuenta sus tareas por la fecha límite (la hecha antes de tiempo va en la semana de su fecha)',
                      {s['lunes']: (s['hechas'], s['pendientes']) for s in semanas} == esperado, json.dumps(semanas, ensure_ascii=False))
            comprobar('Detalle de entregas (M-09): «No entran» dice solo el Evento con fecha esa semana (la Tarea ya entra)',
                      next((s['noEntran'] for s in semanas if s['lunes'] == '2026-11-09'), None) == {'evento': 1}, json.dumps(semanas, ensure_ascii=False))
            comprobar('Detalle de entregas (M-09): la entrega sin fecha y la de fuera de las 5 semanas no salen en ninguna',
                      not any(i in s['hechas'] + s['pendientes'] for s in semanas for i in ('m09-sin-fecha', 'm09-fuera'))
                      and await ev(f'contarEntregasSinFecha({tareas})') == 1)

            # 2) En la página: elegir una semana enseña su detalle, sin la descartada; con el filtro, sin la de otra asignatura
            await ev('document.querySelector(\'[data-columna-grafica][data-grafica="entregas"][data-valor="2026-11-09"]\').click(); 0')
            await A.esperar(500)
            detalle = await ev(js_detalle('entregas')) or {}
            titulos = [f['titulo'] for f in detalle.get('filas', [])]
            comprobar('Detalle de entregas (M-09): en la página, la semana del 9 nov dice sus cifras y sus 6 tareas (sin la descartada)',
                      detalle.get('titulo') == 'Semana del 9 al 15 nov: 3 hechas, 3 pendientes'
                      and sorted(titulos) == sorted(['Inventada a-tiempo', 'Inventada examen-tarde', 'Inventada sin-fecha-hecha', 'Inventada vencida', 'Inventada otra-asignatura', 'Inventada de-tipo-tarea'])
                      and 'Inventada descartada' not in detalle.get('texto', ''), json.dumps(detalle, ensure_ascii=False))
            comprobar('Detalle de entregas (M-09): dice lo que no entra y las que no tienen fecha',
                      'No entran (solo cuentan tareas, entregas y exámenes): 1 de tipo Evento con fecha esta semana.' in detalle.get('texto', '')
                      and '1 tarea, entrega o examen sin fecha: no salen en ninguna semana.' in detalle.get('texto', ''), detalle.get('texto'))
            await ev(f'estadoEstudios.asignatura = "{ASIGNATURA_M09}"; programarRepintado(); 0')
            await A.esperar(600)
            filtrado = await ev(js_detalle('entregas')) or {}
            comprobar('Detalle de entregas (M-09): con el filtro de asignatura, la de otra asignatura no sale (ni en la barra ni en el detalle)',
                      filtrado.get('titulo') == 'Semana del 9 al 15 nov: 3 hechas, 2 pendientes'
                      and 'Inventada otra-asignatura' not in filtrado.get('texto', ''), json.dumps(filtrado, ensure_ascii=False))
            await ev('estadoEstudios.asignatura = null; document.querySelector(\'[data-columna-grafica][data-grafica="entregas"][data-valor="2026-11-02"]\').click(); 0')
            await A.esperar(600)
            sola = await ev(js_detalle('entregas')) or {}
            comprobar('Detalle de entregas (M-09): la del Excel que se marcó sola por su fecha lo dice',
                      [f['estado'] for f in sola.get('filas', [])] == ['Hecha · hecha el mié 4 nov · hecha sola por su fecha'], json.dumps(sola, ensure_ascii=False))
            errores = errores_canvas(A)
            comprobar('Detalle de entregas (M-09): sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await cerrar_pestana_m09(navegador_cdp, conexion, contexto)


async def probar_detalle_cumplir_cuadra(nav, url=URL_PANEL, fecha_simulada=None):
    """M-09 (todo inventado): el % de cada barra de «Cumplir a tiempo» sale de las tareas de su detalle, con las mismas
    reglas: a tiempo, con retraso, vencida, la hecha sin fecha de hecha (no cuenta), las que aún no cuentan y las no
    evaluables; y con el ajuste de semanas a 2 y a 12."""
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        A, conexion, contexto, ev = await abrir_estudios_m09(navegador_cdp, url, fecha_simulada)
        try:
            tareas = json.dumps(SIN_DESCARTADAS_M09, ensure_ascii=False)
            def js_semanas(numero):
                return f'''calcularCumplirPorSemana({tareas}, "{HOY_M09}", {numero}).map((s) => {{
                    const d = detalleCumplirDeLaSemana({tareas}, s.lunes, "{HOY_M09}");
                    const ids = (estado) => d.porEstado[estado].map((t) => t.id);
                    return {{ lunes: s.lunes, barra: s.porcentaje, detalle: d.porcentaje, aTiempo: ids("a-tiempo"), conRetraso: ids("con-retraso"),
                      vencidas: ids("vencida"), aunNo: ids("aun-no-cuenta"), sinFechaDeHecha: d.sinFechaDeHecha.map((t) => t.id), noEvaluables: d.noEvaluables }}; }})'''
            semanas = await ev(js_semanas(4)) or []
            por_lunes = {s['lunes']: s for s in semanas}
            comprobar('Detalle de cumplir (M-09): en cada semana, el % del detalle es el de la barra',
                      len(semanas) == 4 and all(s['barra'] == s['detalle'] for s in semanas), json.dumps(semanas, ensure_ascii=False))
            nueve = por_lunes.get('2026-11-09', {})
            comprobar('Detalle de cumplir (M-09): la semana del 9 nov, 1 a tiempo, 1 con retraso, 2 vencidas, 1 hecha sin fecha de hecha (aparte) y 2 no evaluables',
                      nueve.get('aTiempo') == ['m09-a-tiempo'] and nueve.get('conRetraso') == ['m09-examen-tarde'] and nueve.get('sinFechaDeHecha') == ['m09-sin-fecha-hecha']
                      and nueve.get('vencidas') == ['m09-otra-asignatura', 'm09-vencida'] and nueve.get('noEvaluables') == 2 and nueve.get('barra') == 25,
                      json.dumps(nueve, ensure_ascii=False))
            actual = por_lunes.get('2026-11-16', {})
            comprobar('Detalle de cumplir (M-09): la semana actual, la hecha antes de tiempo cuenta y la que aún no ha llegado no',
                      actual.get('aTiempo') == ['m09-hecha-antes'] and actual.get('aunNo') == ['m09-futura'] and actual.get('barra') == 100,
                      json.dumps(actual, ensure_ascii=False))
            comprobar('Detalle de cumplir (M-09): la hecha sola por su fecha cuenta a tiempo en su semana (candidata a revisar en I-18)',
                      por_lunes.get('2026-11-02', {}).get('aTiempo') == ['m09-sola'], json.dumps(semanas, ensure_ascii=False))
            for numero in (2, 12):
                otras = await ev(js_semanas(numero)) or []
                comprobar(f'Detalle de cumplir (M-09): con {numero} semanas, cada detalle da el % de su barra',
                          len(otras) == numero and otras[-1]['lunes'] == '2026-11-16' and all(s['barra'] == s['detalle'] for s in otras), json.dumps(otras, ensure_ascii=False))

            # En la página: el detalle de la semana del 9 nov, con el estado de cada tarea en texto
            await ev('document.querySelector(\'[data-columna-grafica][data-grafica="cumplir"][data-valor="2026-11-09"]\').click(); 0')
            await A.esperar(500)
            detalle = await ev(js_detalle('cumplir')) or {}
            estados = {f['titulo']: f['estado'] for f in detalle.get('filas', [])}
            comprobar('Detalle de cumplir (M-09): en la página, título con el %, el resumen y el estado de cada tarea en texto',
                      detalle.get('titulo') == 'Semana del 9 al 15 nov: 25 % a tiempo'
                      and '1 a tiempo · 1 con retraso · 2 vencidas sin hacer' in detalle.get('texto', '')
                      and estados == {'Inventada a-tiempo': 'A tiempo · hecha el mar 10 nov', 'Inventada examen-tarde': 'Con retraso · hecha el vie 13 nov',
                                      'Inventada sin-fecha-hecha': 'Hecha · sin fecha de hecha', 'Inventada vencida': 'Vencida sin hacer',
                                      'Inventada otra-asignatura': 'Vencida sin hacer'}
                      and 'No cuentan: 2 tareas no evaluables con fecha esta semana.' in detalle.get('texto', '')
                      and 'No cuentan: 1 hecha sin fecha de hecha.' in detalle.get('texto', ''), json.dumps(detalle, ensure_ascii=False))
            await ev('document.querySelector(\'[data-columna-grafica][data-grafica="cumplir"][data-valor="2026-11-16"]\').click(); 0')
            await A.esperar(500)
            actual_pagina = await ev(js_detalle('cumplir')) or {}
            comprobar('Detalle de cumplir (M-09): en la página, las que aún no cuentan salen aparte',
                      'Aún no cuentan (su fecha no ha llegado):' in actual_pagina.get('texto', '')
                      and {f['titulo']: f['estado'] for f in actual_pagina.get('filas', [])}.get('Inventada futura') == 'Pendiente · aún no cuenta',
                      json.dumps(actual_pagina, ensure_ascii=False))
            errores = errores_canvas(A)
            comprobar('Detalle de cumplir (M-09): sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await cerrar_pestana_m09(navegador_cdp, conexion, contexto)


# I-18 (17 nov, todo inventado): un ejemplo de una semana con una Tarea, una Entrega hecha sin fecha de hecha, un Evento
# y una Tarea sin fecha, para que la barra, el detalle y la lista cuadren con las 4 reglas nuevas.
EJEMPLO_I18 = [
    tarea_m09('i18-tarea', '2026-11-17', tipo='tarea', hecha=True, fechaHecha='2026-11-16'),
    tarea_m09('i18-entrega-sin-fecha-de-hecha', '2026-11-18', hecha=True),
    tarea_m09('i18-evento', '2026-11-19', tipo='evento', evaluable=False),
    tarea_m09('i18-tarea-sin-fecha', tipo='tarea', evaluable=False),
]


async def probar_reglas_i18(nav, fecha_simulada=None):
    """I-18 (17 nov): las 4 reglas nuevas de las gráficas de Estudios, una prueba por regla (todo inventado, con el día
    fijado por parámetro o por simularHoy): 1) una hecha sin fecha de hecha no cuenta en «Cumplir a tiempo»; 2) «Entregas
    por semana» cuenta también las Tareas; 3) la semana actual de «Cumplir a tiempo» va en suave; 4) la cifra grande solo
    cuenta las semanas de la gráfica."""
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        A, conexion, contexto, ev = await abrir_estudios_m09(navegador_cdp, URL_PANEL, fecha_simulada)
        try:
            ejemplo = json.dumps(EJEMPLO_I18, ensure_ascii=False)
            todas = json.dumps(SIN_DESCARTADAS_M09, ensure_ascii=False)
            sin_fecha_de_hecha = json.dumps(tarea_m09('x', '2026-11-12', hecha=True), ensure_ascii=False)

            # Regla 1: hecha sin fecha de hecha no cuenta (ni a tiempo ni con retraso), ni en la lista
            estado = await ev(f'estadoCumplimiento({sin_fecha_de_hecha}, "{HOY_M09}")')
            cumplir = await ev(f'calcularCumplirATiempo([{sin_fecha_de_hecha}], "{HOY_M09}")') or {}
            fila = await ev(f'htmlFilaTareaEstudios({sin_fecha_de_hecha}, [], "{HOY_M09}")') or ''
            comprobar('I-18 regla 1: una hecha sin fecha de hecha no cuenta en «Cumplir a tiempo»',
                      estado is None and cumplir.get('total') == 0 and cumplir.get('porcentaje') is None, f'{estado} {cumplir}')
            comprobar('I-18 regla 1: la fila de la lista no dice «a tiempo» ni «con retraso»',
                      'Hecha' in fila and 'a tiempo' not in fila and 'con retraso' not in fila, fila[:300])

            # Regla 2: «Entregas por semana» cuenta también las Tareas; el Evento sigue fuera; las sin fecha comparten condición
            cuentan = await ev(f'{ejemplo}.map((t) => cuentaEnEntregas(t))')
            sin_fecha = await ev(f'contarEntregasSinFecha({ejemplo})')
            comprobar('I-18 regla 2: cuentan la Tarea y la Entrega con fecha; el Evento y la Tarea sin fecha, no',
                      cuentan == [True, True, False, False], str(cuentan))
            comprobar('I-18 regla 2: las sin fecha se cuentan con la misma condición (la Tarea sin fecha, sí; un Evento sin fecha, no)',
                      sin_fecha == 1 and await ev('contarEntregasSinFecha([{ tipo: "evento" }, { tipo: "examen" }, {}])') == 2, str(sin_fecha))
            comprobar('I-18 regla 2: el subtítulo dice «Tareas, entregas y exámenes»',
                      'Tareas, entregas y exámenes: hechas (sólido)' in await A.texto('[aria-labelledby=titulo-entregas-semana]'))

            # El ejemplo: la barra, el detalle y la lista cuadran en la semana del 16 nov
            barra = await ev(f'calcularEntregasPorSemana({ejemplo}, "{HOY_M09}").find((s) => s.lunes === "2026-11-16")') or {}
            detalle_entregas = await ev(f'(d => ({{ hechas: d.hechas.map((t) => t.id), pendientes: d.pendientes.length, noEntran: d.noEntranPorTipo }}))(detalleEntregasDeLaSemana({ejemplo}, "2026-11-16"))') or {}
            comprobar('I-18 ejemplo: «Entregas por semana», barra y detalle dan 2 hechas (Tarea y Entrega), 0 pendientes y el Evento fuera',
                      barra.get('hechas') == 2 and barra.get('pendientes') == 0 and detalle_entregas.get('hechas') == ['m09-i18-tarea', 'm09-i18-entrega-sin-fecha-de-hecha']
                      and detalle_entregas.get('noEntran') == {'evento': 1}, f'{barra} {detalle_entregas}')
            barra_cumplir = await ev(f'calcularCumplirPorSemana({ejemplo}, "{HOY_M09}").find((s) => s.lunes === "2026-11-16").porcentaje')
            detalle_cumplir = await ev(f'(d => ({{ porcentaje: d.porcentaje, aTiempo: d.porEstado["a-tiempo"].map((t) => t.id), sinFecha: d.sinFechaDeHecha.map((t) => t.id) }}))(detalleCumplirDeLaSemana({ejemplo}, "2026-11-16", "{HOY_M09}"))') or {}
            lista = await ev(f'ordenarHechasPorFecha({ejemplo}).map((t) => t.id)')
            filas = await ev(f'ordenarHechasPorFecha({ejemplo}).map((t) => htmlFilaTareaEstudios(t, [], "{HOY_M09}"))') or []
            comprobar('I-18 ejemplo: «Cumplir a tiempo», la barra (100 %) y el detalle cuadran: la Tarea a tiempo y la Entrega sin fecha de hecha aparte',
                      barra_cumplir == 100 and detalle_cumplir == {'porcentaje': 100, 'aTiempo': ['m09-i18-tarea'], 'sinFecha': ['m09-i18-entrega-sin-fecha-de-hecha']},
                      f'{barra_cumplir} {detalle_cumplir}')
            comprobar('I-18 ejemplo: la lista de hechas tiene las dos y solo la Tarea dice «a tiempo»',
                      sorted(lista) == ['m09-i18-entrega-sin-fecha-de-hecha', 'm09-i18-tarea'] and sum('· a tiempo' in f for f in filas) == 1
                      and not any('con retraso' in f for f in filas), str(lista))

            # Regla 3: la semana actual (última barra) de «Cumplir a tiempo» va en suave, y solo ella
            suaves = await ev('[...document.querySelectorAll("[aria-labelledby=titulo-cumplir] .grafica-barra")].map((b) => b.classList.contains("suave"))') or []
            # La semana del 26 oct no tiene datos (guion, sin barra): quedan 3 barras, y solo la última (la actual) es suave
            comprobar('I-18 regla 3: en «Cumplir a tiempo» solo la última barra (la semana actual) va en suave',
                      suaves == [False, False, True], str(suaves))

            # Regla 4: la cifra grande cuenta solo las semanas de la gráfica (26 oct - 22 nov), como en Hoy
            cifra = await ev(f'calcularCumplirDeLasSemanas({todas}, "{HOY_M09}")') or {}
            comprobar('I-18 regla 4: la cifra cuenta solo las 4 semanas de la gráfica (sin la de 20 oct ni la del 25 nov)',
                      cifra == {'aTiempo': 3, 'conRetraso': 1, 'vencidas': 2, 'total': 6, 'porcentaje': 50}, str(cifra))
            dos = await ev(f'calcularCumplirDeLasSemanas({todas}, "{HOY_M09}", 2).porcentaje')
            comprobar('I-18 regla 4: con 2 semanas, la cifra cambia con ellas (del 9 al 22 nov)', dos == 40, str(dos))
            texto = await A.texto('[aria-labelledby=titulo-cumplir]')
            comprobar('I-18 regla 4: la tarjeta dice 50 % y «en las últimas 4 semanas»',
                      '50 %' in await A.texto('#titulo-cumplir + .cifra-resumen') and 'en las últimas 4 semanas' in texto, texto[:200])
            resumen = await ev(f'htmlResumenEstudios({{ tasks: {todas}, asignaturas: [] }}, "{HOY_M09}")') or ''
            comprobar('I-18 regla 4: el resumen de Estudios en Hoy da la misma cifra', 'Cumplir a tiempo: 50 %' in resumen, resumen[-200:])
            errores = errores_canvas(A)
            comprobar('I-18: sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await cerrar_pestana_m09(navegador_cdp, conexion, contexto)


async def pulsar_en(pestana, x, y):
    """Pulsa con el ratón de verdad en ese punto (mover, bajar y subir el botón)."""
    await pestana.enviar('Input.dispatchMouseEvent', type='mouseMoved', x=x, y=y)
    for tipo in ('mousePressed', 'mouseReleased'):
        await pestana.enviar('Input.dispatchMouseEvent', type=tipo, x=x, y=y, button='left', clickCount=1)
    await pestana.esperar(500)


async def tocar_en(pestana, x, y):
    """Toca la pantalla con un dedo en ese punto (empezar y terminar el toque)."""
    await pestana.enviar('Input.dispatchTouchEvent', type='touchStart', touchPoints=[{'x': x, 'y': y}])
    await pestana.enviar('Input.dispatchTouchEvent', type='touchEnd', touchPoints=[])
    await pestana.esperar(600)


async def llevar_a_la_vista(ev, grafica):
    """Desplaza la página para que la gráfica se vea entera (los clics de verdad van a un punto de la pantalla)."""
    await ev(f'document.querySelector(\'[data-columna-grafica][data-grafica="{grafica}"]\').closest(".grafica-con-columnas").scrollIntoView({{ block: "center", behavior: "instant" }}); 0')


async def probar_detalle_barras_raton_y_toque(nav, url=URL_PANEL, fecha_simulada=None):
    """M-09 (todo inventado): con el ratón, pasar por encima de una columna solo la resalta; pulsarla la elige y su detalle
    sale debajo; pulsar otra cambia el detalle; pulsar la misma lo cierra. En el móvil, lo mismo tocando."""
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        A, conexion, contexto, ev = await abrir_estudios_m09(navegador_cdp, url, fecha_simulada)
        try:
            vacio = await ev(js_detalle('entregas')) or {}
            comprobar('Detalle con ratón (M-09): al abrir la página no hay ninguna semana elegida, y lo dice',
                      vacio.get('titulo') is None and vacio.get('texto') == 'Elige una semana de la gráfica para ver qué tareas cuenta.'
                      and not any(c['elegida'] for c in await ev(js_columnas('entregas')) or [{'elegida': True}]), json.dumps(vacio, ensure_ascii=False))
            await llevar_a_la_vista(ev, 'entregas')
            columnas = await ev(js_columnas('entregas')) or []
            tercera = columnas[2] if len(columnas) == 5 else {'x': 0, 'y': 0}
            await A.enviar('Input.dispatchMouseEvent', type='mouseMoved', x=tercera['x'], y=tercera['y'])
            await A.esperar(300)
            encima = (await ev(js_columnas('entregas')) or [{}] * 3)[2]
            comprobar('Detalle con ratón (M-09): pasar por encima resalta la columna (borde discontinuo) y no abre nada',
                      encima.get('borde') == 'dashed' and not encima.get('elegida') and (await ev(js_detalle('entregas')) or {}).get('titulo') is None, json.dumps(encima))
            await pulsar_en(A, tercera['x'], tercera['y'])
            elegida = await ev(js_columnas('entregas')) or []
            detalle = await ev(js_detalle('entregas')) or {}
            comprobar('Detalle con ratón (M-09): pulsar la columna de la semana actual la elige (aria-pressed, borde continuo) y su detalle sale debajo',
                      [c['elegida'] for c in elegida] == [False, False, True, False, False] and elegida[2]['borde'] == 'solid'
                      and detalle.get('titulo') == 'Semana del 16 al 22 nov: 1 hecha, 1 pendiente'
                      and await ev('document.querySelector("#detalle-entregas").getBoundingClientRect().top >= document.querySelector(\'.grafica-con-columnas:has([data-grafica="entregas"])\').getBoundingClientRect().bottom'),
                      json.dumps([elegida, detalle], ensure_ascii=False))
            segunda = columnas[1] if len(columnas) == 5 else {'x': 0, 'y': 0}
            await pulsar_en(A, segunda['x'], segunda['y'])
            otra = await ev(js_detalle('entregas')) or {}
            comprobar('Detalle con ratón (M-09): pulsar otra columna cambia el detalle a esa semana',
                      otra.get('titulo') == 'Semana del 9 al 15 nov: 3 hechas, 3 pendientes'
                      and [c['elegida'] for c in await ev(js_columnas('entregas')) or []] == [False, True, False, False, False], json.dumps(otra, ensure_ascii=False))
            await pulsar_en(A, segunda['x'], segunda['y'])
            cerrado = await ev(js_detalle('entregas')) or {}
            comprobar('Detalle con ratón (M-09): pulsar la misma columna cierra el detalle',
                      cerrado.get('titulo') is None and not any(c['elegida'] for c in await ev(js_columnas('entregas')) or [{'elegida': True}]), json.dumps(cerrado, ensure_ascii=False))
            # «Siguiente ›» y «Cerrar»: el foco se queda en el botón, o vuelve a la columna al cerrar
            await ev('document.querySelector(\'[data-columna-grafica][data-grafica="entregas"][data-valor="2026-11-30"]\').click(); 0')
            await A.esperar(500)
            await ev('document.querySelector(\'[data-clave-foco="entregas-anterior"]\').click(); 0')
            await A.esperar(500)
            tras_anterior = await ev('[document.querySelector("#detalle-entregas h3")?.textContent, document.activeElement?.dataset.claveFoco]')
            await ev('document.querySelector(\'[data-clave-foco="entregas-cerrar"]\').click(); 0')
            await A.esperar(500)
            comprobar('Detalle con ratón (M-09): «‹ Semana anterior» pasa a la semana de antes (el foco se queda en él) y «Cerrar» lo cierra con el foco en la columna',
                      tras_anterior == ['Semana del 23 al 29 nov: 1 hecha, 0 pendientes', 'entregas-anterior']
                      and await ev('document.activeElement?.dataset.claveFoco') == 'entregas-columna-2026-11-23'
                      and (await ev(js_detalle('entregas')) or {}).get('titulo') is None, str(tras_anterior))
            await ev('document.querySelector(\'[data-columna-grafica][data-grafica="entregas"][data-valor="2026-11-30"]\').click(); 0')
            await A.esperar(500)
            await ev('document.querySelector(\'[data-clave-foco="entregas-siguiente"]\').click(); 0')
            await A.esperar(500)
            comprobar('Detalle con ratón (M-09): en la última semana, «Semana siguiente ›» está desactivado (aria-disabled) y no cambia nada',
                      await ev('document.querySelector(\'[data-clave-foco="entregas-siguiente"]\').getAttribute("aria-disabled")') == 'true'
                      and (await ev(js_detalle('entregas')) or {}).get('titulo') == 'Semana del 30 nov al 6 dic: 0 hechas, 0 pendientes')
            await ev('document.querySelector(\'[data-clave-foco="entregas-cerrar"]\').click(); 0')
            await A.esperar(400)

            # En el móvil, tocando
            await A.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
            await A.enviar('Emulation.setTouchEmulationEnabled', enabled=True, maxTouchPoints=1)
            await A.esperar(500)
            await llevar_a_la_vista(ev, 'cumplir')
            columnas = await ev(js_columnas('cumplir')) or []
            ultima = columnas[-1] if columnas else {'x': 0, 'y': 0}
            await tocar_en(A, ultima['x'], ultima['y'])
            tocado = await ev(js_detalle('cumplir')) or {}
            comprobar('Detalle tocando (M-09): a 390 px, tocar la columna de la semana actual la elige y su detalle sale debajo',
                      tocado.get('titulo') == 'Semana del 16 al 22 nov: 100 % a tiempo' and (await ev(js_columnas('cumplir')) or [{}])[-1].get('elegida'),
                      json.dumps(tocado, ensure_ascii=False))
            await llevar_a_la_vista(ev, 'cumplir')
            columnas = await ev(js_columnas('cumplir')) or []
            ultima = columnas[-1] if columnas else {'x': 0, 'y': 0}
            await tocar_en(A, ultima['x'], ultima['y'])
            comprobar('Detalle tocando (M-09): volver a tocarla cierra el detalle', (await ev(js_detalle('cumplir')) or {}).get('titulo') is None)
            await A.enviar('Emulation.setTouchEmulationEnabled', enabled=False)
            errores = errores_canvas(A)
            comprobar('Detalle con ratón y tocando (M-09): sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await cerrar_pestana_m09(navegador_cdp, conexion, contexto)


async def probar_detalle_barras_teclado(nav, url=URL_PANEL, fecha_simulada=None):
    """M-09 (todo inventado): cada gráfica es un solo paso del tabulador; ← → Inicio y Fin se mueven entre columnas (sin
    elegir si no hay ninguna elegida; con una elegida, la elegida sigue al foco); Intro elige y Espacio cierra; el foco se
    ve; y tras un repintado por un cambio de datos, sigue elegida la misma semana y el foco vuelve a su columna."""
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        A, conexion, contexto, ev = await abrir_estudios_m09(navegador_cdp, url, fecha_simulada)
        try:
            columnas = await ev(js_columnas('entregas')) or []
            comprobar('Detalle con teclado (M-09): solo una columna entra con el tabulador (la de la semana actual, si no hay ninguna elegida)',
                      [c['tabindex'] for c in columnas] == [-1, -1, 0, -1, -1]
                      and [c['tabindex'] for c in await ev(js_columnas('cumplir')) or []] == [-1, -1, -1, 0], json.dumps(columnas))
            # Se llega con el tabulador desde el título de la tarjeta (con tabindex para poder empezar ahí)
            await ev('(t => { t.setAttribute("tabindex", "-1"); t.focus(); })(document.querySelector("#titulo-entregas-semana")); 0')
            pasos = []
            for _ in range(6):
                await pulsar_tecla(A, 'Tab', 9)
                pasos.append(await ev('document.activeElement?.dataset.claveFoco || document.activeElement?.className || document.activeElement?.tagName'))
                if pasos[-1] == 'entregas-columna-2026-11-16':
                    break
            con_foco = (await ev(js_columnas('entregas')) or [{}] * 3)[2]
            comprobar('Detalle con teclado (M-09): con el tabulador se llega a la columna de la semana actual y el foco se ve (contorno)',
                      pasos[-1:] == ['entregas-columna-2026-11-16'] and con_foco.get('contorno') == 'solid', json.dumps([pasos, con_foco]))
            await pulsar_tecla(A, 'Tab', 9)
            comprobar('Detalle con teclado (M-09): el siguiente tabulador sale de la gráfica (no pasa por las otras columnas)',
                      not await ev('document.activeElement?.matches("[data-columna-grafica]")'))
            await ev('document.querySelector(\'[data-clave-foco="entregas-columna-2026-11-16"]\').focus(); 0')
            await pulsar_tecla(A, 'ArrowRight', 39)
            tras_flecha = await ev(js_columnas('entregas')) or []
            comprobar('Detalle con teclado (M-09): sin ninguna elegida, → mueve el foco a la columna siguiente sin elegirla',
                      [c['conFoco'] for c in tras_flecha] == [False, False, False, True, False] and not any(c['elegida'] for c in tras_flecha)
                      and [c['tabindex'] for c in tras_flecha] == [-1, -1, -1, 0, -1], json.dumps(tras_flecha))
            await pulsar_tecla_que_acciona(A, 'Enter')
            await A.esperar(300)
            comprobar('Detalle con teclado (M-09): Intro elige la columna con el foco y el foco se queda en ella',
                      (await ev(js_detalle('entregas')) or {}).get('titulo') == 'Semana del 23 al 29 nov: 1 hecha, 0 pendientes'
                      and await ev('document.activeElement?.dataset.claveFoco') == 'entregas-columna-2026-11-23')
            await pulsar_tecla(A, 'Home', 36)
            await A.esperar(300)
            inicio = await ev('[document.querySelector("#detalle-entregas h3")?.textContent, document.activeElement?.dataset.claveFoco]')
            await pulsar_tecla(A, 'End', 35)
            await A.esperar(300)
            fin = await ev('[document.querySelector("#detalle-entregas h3")?.textContent, document.activeElement?.dataset.claveFoco]')
            await pulsar_tecla(A, 'ArrowLeft', 37)
            await A.esperar(300)
            izquierda = await ev('[document.querySelector("#detalle-entregas h3")?.textContent, document.activeElement?.dataset.claveFoco]')
            comprobar('Detalle con teclado (M-09): con una elegida, Inicio, Fin y ← cambian de semana y el foco va con ella',
                      inicio == ['Semana del 2 al 8 nov: 1 hecha, 0 pendientes', 'entregas-columna-2026-11-02']
                      and fin == ['Semana del 30 nov al 6 dic: 0 hechas, 0 pendientes', 'entregas-columna-2026-11-30']
                      and izquierda == ['Semana del 23 al 29 nov: 1 hecha, 0 pendientes', 'entregas-columna-2026-11-23'], json.dumps([inicio, fin, izquierda], ensure_ascii=False))
            desplazamiento = await ev('window.scrollY')
            await pulsar_tecla(A, 'Home', 36)
            await A.esperar(300)
            comprobar('Detalle con teclado (M-09): Inicio en una columna no mueve la página', await ev('window.scrollY') == desplazamiento)
            # Repintado por un cambio de datos (como una sincronización): sigue elegida la misma semana y el foco en su columna
            await ev('store.set("tasks", "m09-nueva", { id: "m09-nueva", titulo: "Inventada nueva", categoria: "estudios", origen: "mia", tipo: "entrega", evaluable: true, hecha: false, fecha: "2026-11-05", asignatura: "asignatura-m09", creada: "2026-11-18" }); 0')
            await A.esperar(800)
            comprobar('Detalle con teclado (M-09): tras un cambio de datos, la misma semana sigue elegida (con la tarea nueva) y el foco vuelve a su columna',
                      (await ev(js_detalle('entregas')) or {}).get('titulo') == 'Semana del 2 al 8 nov: 1 hecha, 1 pendiente'
                      and await ev('document.activeElement?.dataset.claveFoco') == 'entregas-columna-2026-11-02')
            await pulsar_tecla_que_acciona(A, ' ')
            await A.esperar(300)
            comprobar('Detalle con teclado (M-09): Espacio sobre la elegida cierra el detalle y el foco se queda en la columna',
                      (await ev(js_detalle('entregas')) or {}).get('titulo') is None and await ev('document.activeElement?.dataset.claveFoco') == 'entregas-columna-2026-11-02')
            errores = errores_canvas(A)
            comprobar('Detalle con teclado (M-09): sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await cerrar_pestana_m09(navegador_cdp, conexion, contexto)


JS_TAMANOS_DETALLE = '''(() => {
    const cajas = (selector) => [...document.querySelectorAll(selector)].map((e) => e.getBoundingClientRect()).map((c) => [Math.round(c.width), Math.round(c.height)]);
    const detalle = (g) => document.querySelector("#detalle-" + g), grafica = (g) => document.querySelector('.grafica-con-columnas:has([data-grafica="' + g + '"])');
    const enColumna = (g) => detalle(g) && grafica(g) && detalle(g).getBoundingClientRect().top >= grafica(g).getBoundingClientRect().bottom
      && Math.abs(detalle(g).getBoundingClientRect().left - grafica(g).getBoundingClientRect().left) < 2;
    return { entregas: cajas('[data-columna-grafica][data-grafica="entregas"]'), cumplir: cajas('[data-columna-grafica][data-grafica="cumplir"]'),
      botones: cajas(".detalle-grafica .boton"), anchoPagina: document.documentElement.scrollWidth, anchoVentana: innerWidth,
      debajo: enColumna("entregas") && enColumna("cumplir") };
})()'''


async def probar_detalle_barras_tamanos(nav, url=URL_PANEL, fecha_simulada=None):
    """M-09 (todo inventado): en 1280 y 390 px, al 100 % y con el texto al máximo, las columnas y los botones del detalle
    miden 44 px o más (con 12 semanas en el móvil las columnas no caben a 44: quedan «anterior» y «siguiente», de 44); no
    hay desplazamiento horizontal; y el detalle va debajo de su gráfica, en la misma columna."""
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        A, conexion, contexto, ev = await abrir_estudios_m09(navegador_cdp, url, fecha_simulada)
        try:
            await ev('estadoEstudios.semanaEntregas = "2026-11-09"; estadoEstudios.semanaCumplir = "2026-11-09"; programarRepintado(); 0')
            await A.esperar(500)
            minimo = lambda cajas: min([min(c) for c in cajas] or [0])
            for ancho, alto, movil in ((1280, 1000, False), (ANCHO_MOVIL, ALTO_MOVIL, True)):
                await A.enviar('Emulation.setDeviceMetricsOverride', width=ancho, height=alto, deviceScaleFactor=2 if movil else 1, mobile=movil)
                for tamano in (100, 150):
                    await ev(f'elegirTamanoTexto({tamano}); 0')
                    await A.esperar(500)
                    medidas = await ev(JS_TAMANOS_DETALLE) or {}
                    comprobar(f'Detalle a {ancho} px y {tamano} % (M-09): columnas y botones de 44 px o más, sin desplazamiento horizontal y el detalle debajo de su gráfica',
                              minimo(medidas.get('entregas', [])) >= 44 and minimo(medidas.get('cumplir', [])) >= 44 and minimo(medidas.get('botones', [])) >= 44
                              and len(medidas.get('botones', [])) == 6 and medidas.get('anchoPagina', 9999) <= ancho and medidas.get('debajo'), json.dumps(medidas))
            await ev('elegirTamanoTexto(100); 0')
            # Con 12 semanas en el móvil
            await ev('guardarValoresAjustes({ semanasCumplirATiempo: 12 }).then(() => programarRepintado()); 0')
            await A.esperar(800)
            medidas = await ev(JS_TAMANOS_DETALLE) or {}
            cumplir = medidas.get('cumplir', [])
            comprobar('Detalle a 390 px con 12 semanas (M-09): 12 columnas que no caben a 44 px, pero «anterior», «siguiente» y «Cerrar» sí miden 44, y sin desplazamiento horizontal',
                      len(cumplir) == 12 and min(c[0] for c in cumplir) < 44 and min(c[1] for c in cumplir) >= 44
                      and minimo(medidas.get('botones', [])) >= 44 and medidas.get('anchoPagina', 9999) <= ANCHO_MOVIL, json.dumps(medidas))
            errores = errores_canvas(A)
            comprobar('Detalle de tamaños (M-09): sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await cerrar_pestana_m09(navegador_cdp, conexion, contexto)


async def probar_detalle_barras_sin_solo_color(nav, url=URL_PANEL, fecha_simulada=None):
    """M-09 (todo inventado): la columna elegida no se distingue solo por el color (borde continuo frente a ninguno,
    aria-pressed y el título del detalle con su semana), y el estado de cada tarea del detalle va en texto; cada columna
    tiene un nombre para el lector de pantalla y el grupo, el suyo."""
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        A, conexion, contexto, ev = await abrir_estudios_m09(navegador_cdp, url, fecha_simulada)
        try:
            await ev('document.querySelector(\'[data-columna-grafica][data-grafica="entregas"][data-valor="2026-11-09"]\').click(); 0')
            await A.esperar(500)
            columnas = await ev(js_columnas('entregas')) or []
            elegida = next((c for c in columnas if c['elegida']), {})
            otras = [c for c in columnas if not c['elegida']]
            comprobar('Detalle sin solo color (M-09): la elegida tiene un borde continuo que se ve y las demás ninguno, además de aria-pressed',
                      elegida.get('borde') == 'solid' and elegida.get('conBorde') and otras and not any(c['conBorde'] for c in otras), json.dumps(columnas))
            comprobar('Detalle sin solo color (M-09): cada columna tiene su nombre con las cifras y el grupo dice de qué gráfica es',
                      [c['nombre'] for c in columnas] == ['Semana del 2 nov: 1 hecha, 0 pendientes', 'Semana del 9 nov: 3 hechas, 3 pendientes',
                                                           'Semana del 16 nov: 1 hecha, 1 pendiente', 'Semana del 23 nov: 1 hecha, 0 pendientes',
                                                           'Semana del 30 nov: 0 hechas, 0 pendientes']
                      and await ev('document.querySelector(\'[data-grafica="entregas"]\').closest("[role=group]")?.getAttribute("aria-label")') == 'Semanas de «Entregas por semana»'
                      and await ev('document.querySelector(\'[data-grafica="entregas"]\').getAttribute("aria-controls")') == 'detalle-entregas',
                      json.dumps([c['nombre'] for c in columnas], ensure_ascii=False))
            detalle = await ev(js_detalle('entregas')) or {}
            comprobar('Detalle sin solo color (M-09): el estado de cada tarea va en texto («Hecha · …», «Pendiente · vencida»)',
                      detalle.get('filas') and all(f['estado'].startswith(('Hecha · ', 'Pendiente')) for f in detalle['filas'])
                      and any(f['estado'] == 'Pendiente · vencida' for f in detalle['filas']), json.dumps(detalle, ensure_ascii=False))
        finally:
            await cerrar_pestana_m09(navegador_cdp, conexion, contexto)


async def probar_por_confirmar_estudios(nav):
    """Etapa 4: en Estudios, una entrega o tarea del Excel o de Canvas con fecha pasada sale «Por confirmar» (chip naranja,
    sin botones), no cuenta en «Cumplir a tiempo» ni como vencida, y el detalle la enseña aparte. Las fuentes ya no
    la marcan hecha solas: solo los exámenes y los eventos."""
    hoy = '2026-11-04'  # miércoles
    ayer, antes = dia_mas(hoy, -1), dia_mas(hoy, -2)
    lunes = await nav.evaluar(f'calcularSemana("{hoy}")[0]')
    def evaluable(id, fecha, hecha=False, **otros):
        return tarea(id, fecha, hecha, categoria='estudios', origen='excel', tipo='entrega', evaluable=True, **otros)

    # Regla 2 en la sincronización: solo examen y evento se marcan hechos solos por su fecha
    for tipo, origen, esperado in (('entrega', 'excel', False), ('tarea', 'canvas', False), ('examen', 'excel', True), ('evento', 'canvas', True)):
        resultado = await nav.evaluar(f'debeCompletarsePorFecha("{origen}", {{ fecha: "{ayer}", tipo: "{tipo}" }}, "{hoy}")')
        comprobar(f'Sincronización: una fila pasada de tipo {tipo} ({origen}) {"se marca hecha sola" if esperado else "no se marca hecha sola"}', resultado is esperado)
    cambiada = await nav.evaluar(f'debeCompletarsePorFecha("excel", {{ fecha: "{ayer}", tipo: "examen" }}, "{hoy}", {{ tipo: "entrega" }})')
    comprobar('Sincronización: manda el tipo guardado en la tarea (cambiado a mano) sobre el leído', cambiada is False)

    # «Cumplir a tiempo»: no cuenta hasta responder; «Sí» = a tiempo; «No» = vencida; si se marca después, con retraso
    por_confirmar = evaluable('pc', ayer)
    hechas = [evaluable('ok', antes, True, fechaHecha=antes), evaluable('tarde', antes, True, fechaHecha=ayer)]
    async def cumplir(tareas):
        return await nav.evaluar(f'calcularCumplirATiempo({json.dumps(tareas)}, "{hoy}")')
    base = await cumplir(hechas)
    con = await cumplir(hechas + [por_confirmar])
    comprobar('Cumplir a tiempo: una por confirmar no cuenta (ni a tiempo, ni con retraso, ni vencida)', con == base and con['total'] == 2, str(con))
    si = await cumplir(hechas + [{**por_confirmar, 'hecha': True, 'fechaHecha': ayer}])
    comprobar('Cumplir a tiempo: «Sí» (hecha el día de su fecha) cuenta a tiempo', si['aTiempo'] == base['aTiempo'] + 1, str(si))
    no = await cumplir(hechas + [{**por_confirmar, 'confirmacion': 'no'}])
    comprobar('Cumplir a tiempo: «No» cuenta como vencida', no['vencidas'] == 1 and no['total'] == 3, str(no))
    despues = await cumplir(hechas + [{**por_confirmar, 'confirmacion': 'no', 'hecha': True, 'fechaHecha': hoy}])
    comprobar('Cumplir a tiempo: «No» y marcarla después cuenta con retraso', despues['conRetraso'] == base['conRetraso'] + 1, str(despues))
    detalle = await nav.evaluar(f'detalleCumplirDeLaSemana({json.dumps(hechas + [por_confirmar])}, "{lunes}", "{hoy}")')
    comprobar('Detalle de Cumplir a tiempo: la enseña aparte, no en «aún no cuenta» ni en «vencida»',
              [t['id'] for t in detalle['porConfirmar']] == ['pc'] and not detalle['porEstado']['vencida'] and not detalle['porEstado']['aun-no-cuenta'], str(detalle)[:300])
    html = await nav.evaluar(f'detalleDeCumplir({json.dumps(hechas + [por_confirmar])}, "{lunes}", [], "{hoy}").contenido')
    comprobar('Detalle de Cumplir a tiempo: dice «Por confirmar» y que no cuenta hasta responder en Hoy', 'Por confirmar' in html and 'responda' in html, html[:200])
    vencidas = await nav.evaluar(f'filtrarTareasEstudios({json.dumps([por_confirmar, {**por_confirmar, "id": "no", "confirmacion": "no"}])}, "vencidas", "{hoy}").map(t => t.id).join()')
    comprobar('Filtro «Vencidas» de Estudios: no incluye la por confirmar, sí la respondida «No»', vencidas == 'no', vencidas)

    # Si la fecha cambia en la fuente, la respuesta «No» se borra (se vuelve a preguntar); con la misma fecha se conserva
    base = evaluable('pc-fecha', ayer, confirmacion='no', claveFuente='k')
    await nav.evaluar(f'store.set("tasks", "pc-fecha", {json.dumps(base)})')
    await nav.evaluar(f'actualizarDesdeFuente("excel", {json.dumps(base)}, {{ clave: "k", fecha: "{ayer}" }}, false, "{hoy}")')
    igual = await nav.evaluar('store.get("tasks", "pc-fecha")')
    await nav.evaluar(f'actualizarDesdeFuente("excel", {json.dumps(base)}, {{ clave: "k", fecha: "{antes}" }}, false, "{hoy}")')
    cambiada_fecha = await nav.evaluar('store.get("tasks", "pc-fecha")')
    comprobar('Fecha cambiada en la fuente: borra «No» y vuelve a estar por confirmar (misma fecha: se conserva)',
              igual.get('confirmacion') == 'no' and cambiada_fecha['fecha'] == antes and 'confirmacion' not in cambiada_fecha
              and await nav.evaluar(f'estaPorConfirmar({json.dumps(cambiada_fecha)}, "{hoy}")') is True, str(cambiada_fecha))
    await nav.evaluar('store.remove("tasks", "pc-fecha")')

    # La lista de Estudios: chip naranja «Por confirmar», sin botones de respuesta, y no se llama «vencida»
    copia = await guardar_colecciones(nav)
    await nav.evaluar(f'simularHoy("{hoy}")')
    await nav.evaluar(f'store.set("tasks", "pc-est", {json.dumps(evaluable("pc-est", ayer, titulo="Entrega por confirmar de prueba"))})')
    await nav.evaluar('location.hash = "#estudios/tareas"')
    await nav.esperar(800)
    fila = await nav.evaluar('[...document.querySelectorAll("[data-lista=tareas-estudios] .fila-tarea")].find(f => f.textContent.includes("Entrega por confirmar de prueba"))?.textContent || ""')
    comprobar('Lista de Estudios: la fila lleva «Por confirmar» y no «Vencida»', 'Por confirmar' in fila and 'Vencida' not in fila, fila[:200])
    comprobar('Lista de Estudios: sin botones «Sí, la hice» / «No» (se responde en Hoy)', not await nav.se_ve('[data-accion="confirmar-hecha"]') and not await nav.se_ve('[data-accion="confirmar-no"]'))
    await restaurar_colecciones(nav, copia)
    await nav.evaluar('simularHoy(null)')
    await nav.esperar(400)


async def probar_hechas_tarjeta_propia(nav):
    """Etapa 7a: «Hechas» ya no es un filtro de «Tareas»: es una tarjeta propia, plegada por defecto, con el selector
    «Por asignatura / Por fecha». El orden se recuerda en este dispositivo (localStorage), como el plegado."""
    hoy = '2026-11-04'
    ayer, antes = dia_mas(hoy, -1), dia_mas(hoy, -3)
    copia = await guardar_colecciones(nav)
    await nav.evaluar(f'simularHoy("{hoy}")')
    # Dos asignaturas con dos hechas cada una; la más reciente de cada una no es la del mismo día
    primera, segunda = 'asig-h7a-uno', 'asig-h7a-dos'  # Asignaturas propias de la prueba (se quitan al restaurar)
    for id, nombre in ((primera, 'Asignatura uno'), (segunda, 'Asignatura dos')):
        await nav.evaluar(f'store.set("asignaturas", "{id}", {{ id: "{id}", nombre: "{nombre}", nombreCompleto: "", aliasExcel: [], aliasCanvas: [] }})')
    hechas = [('h7a-p1', 'Matemáticas uno', primera, antes), ('h7a-l1', 'Marcas uno', segunda, hoy),
              ('h7a-p2', 'Matemáticas dos', primera, ayer), ('h7a-l2', 'Marcas dos', segunda, antes)]
    for id, titulo, asignatura, fecha_hecha in hechas:
        datos = tarea(id, fecha_hecha, True, categoria='estudios', origen='mia', tipo='entrega', titulo=titulo, asignatura=asignatura, fechaHecha=fecha_hecha)
        await nav.evaluar(f'store.set("tasks", "{id}", {json.dumps(datos)})')
    # Como un dispositivo nuevo: sin plegado ni orden guardados, y sin el orden leído en memoria
    await nav.evaluar('localStorage.removeItem("panel-dispositivo:ordenHechas"); localStorage.removeItem("panel-dispositivo:plegados"); preferenciasPlegado = null; estadoEstudios.ordenHechas = null; location.hash = "#hoy"')
    await nav.esperar(400)
    await nav.evaluar('location.hash = "#estudios/tareas"')
    await nav.esperar(900)

    plegada = await nav.evaluar('''(t => ({ existe: !!t, clase: !!t && t.classList.contains('tarjeta-plegada'),
        expandida: t?.querySelector(':scope > .tarjeta-cabecera > .boton-plegar')?.getAttribute('aria-expanded'),
        oculto: t?.querySelector(':scope > .tarjeta-cuerpo')?.hidden }))(document.querySelector('section[data-plegable="hechas-estudios"]'))''') or {}
    comprobar('«Hechas»: es una tarjeta propia y empieza plegada (flecha cerrada, cuerpo oculto)',
              plegada == {'existe': True, 'clase': True, 'expandida': 'false', 'oculto': True}, str(plegada))
    comprobar('«Hechas»: ya no es un filtro de «Tareas»', not await nav.evaluar('!!document.querySelector("[data-accion=filtrar-tareas-estudios][data-filtro=hechas]")'))
    comprobar('«Hechas»: sus botones de orden miden al menos 44 px de alto',
              # Margen de medio píxel: el navegador a veces mide 43,99997 px en una caja de 44 px (redondeo, no un fallo)
              await nav.evaluar('[...document.querySelectorAll("[data-accion=ordenar-hechas]")].every(b => b.getBoundingClientRect().height >= 44 - 0.5 || b.closest(".tarjeta-plegada"))'))

    # Se abre la tarjeta con su flecha y se mira el orden inicial: por asignatura
    await nav.pulsar('[data-plegable="hechas-estudios"] .boton-plegar', 400)
    por_asignatura = await nav.evaluar('''({ grupos: [...document.querySelectorAll('[data-plegable="hechas-estudios"] .titulo-grupo-hechas')].map(h => h.firstChild.textContent.trim()),
        filas: [...document.querySelectorAll('[data-lista="hechas-estudios"] .fila-tarea-titulo')].map(e => e.textContent.trim()),
        presionado: document.querySelector('[data-accion="ordenar-hechas"][aria-pressed="true"]')?.dataset.orden })''') or {}
    comprobar('«Hechas» por asignatura (orden inicial): un grupo por asignatura y, dentro, la más reciente primero',
              por_asignatura.get('presionado') == 'asignatura' and len(por_asignatura.get('grupos', [])) >= 2
              and [f for f in por_asignatura.get('filas', []) if f in ('Matemáticas uno', 'Matemáticas dos')] == ['Matemáticas dos', 'Matemáticas uno']
              and [f for f in por_asignatura.get('filas', []) if f in ('Marcas uno', 'Marcas dos')] == ['Marcas uno', 'Marcas dos'], str(por_asignatura))

    # Por fecha: una sola lista, de la más reciente a la más antigua, sin grupos; y se guarda en el dispositivo
    await nav.pulsar('[data-accion="ordenar-hechas"][data-orden="fecha"]', 700)
    por_fecha = await nav.evaluar('''({ grupos: document.querySelectorAll('[data-plegable="hechas-estudios"] .titulo-grupo-hechas').length,
        filas: [...document.querySelectorAll('[data-lista="hechas-estudios"] .fila-tarea-titulo')].map(e => e.textContent.trim()),
        presionado: document.querySelector('[data-accion="ordenar-hechas"][aria-pressed="true"]')?.dataset.orden,
        abierta: !document.querySelector('[data-plegable="hechas-estudios"]').classList.contains('tarjeta-plegada'),
        foco: document.activeElement?.dataset?.accion + ':' + document.activeElement?.dataset?.orden })''') or {}
    propias = [f for f in por_fecha.get('filas', []) if f in ('Matemáticas uno', 'Matemáticas dos', 'Marcas uno', 'Marcas dos')]
    comprobar('«Hechas» por fecha: sin grupos y la más reciente primero (el orden elegido sigue abierto y con el foco en su botón)',
              por_fecha.get('grupos') == 0 and por_fecha.get('presionado') == 'fecha' and propias == ['Marcas uno', 'Matemáticas dos', 'Matemáticas uno', 'Marcas dos']
              and por_fecha.get('abierta') is True and por_fecha.get('foco') == 'ordenar-hechas:fecha', str(por_fecha))
    comprobar('«Hechas»: el orden elegido se guarda en este dispositivo (panel-dispositivo:ordenHechas)',
              await nav.evaluar('localStorage.getItem("panel-dispositivo:ordenHechas")') == 'fecha')

    # Al volver a abrir el panel (memoria vacía) se recupera el orden guardado; un valor roto cae al inicial
    await nav.evaluar('estadoEstudios.ordenHechas = null; location.hash = "#hoy"')
    await nav.esperar(400)
    await nav.evaluar('location.hash = "#estudios/tareas"')
    await nav.esperar(900)
    comprobar('«Hechas»: tras recargar, vuelve el orden guardado («Por fecha»)',
              await nav.evaluar('document.querySelector(\'[data-accion="ordenar-hechas"][aria-pressed="true"]\')?.dataset.orden') == 'fecha')
    await nav.evaluar('localStorage.setItem("panel-dispositivo:ordenHechas", "cualquiera"); estadoEstudios.ordenHechas = null; location.hash = "#hoy"')
    await nav.esperar(400)
    await nav.evaluar('location.hash = "#estudios/tareas"')
    await nav.esperar(900)
    comprobar('«Hechas»: un orden guardado que no existe se ignora (vuelve «Por asignatura»)',
              await nav.evaluar('document.querySelector(\'[data-accion="ordenar-hechas"][aria-pressed="true"]\')?.dataset.orden') == 'asignatura')

    await nav.evaluar('localStorage.removeItem("panel-dispositivo:ordenHechas"); localStorage.removeItem("panel-dispositivo:plegados"); preferenciasPlegado = null; estadoEstudios.ordenHechas = null')
    await restaurar_colecciones(nav, copia)
    await nav.evaluar('simularHoy(null)')
    await nav.esperar(400)


# ---------------------------------------------------------------------------
# Etapa 7d: Estudios en subpestañas
# ---------------------------------------------------------------------------

CLAVE_SUBPESTANA_ESTUDIOS = 'panel-dispositivo:subpestana:estudios'
# Un título que sale siempre (no los de bloques condicionales) por bloque y por subpestaña
TITULOS_POR_SUBPESTANA_ESTUDIOS = {
    'semana': ['#titulo-proximos-estudios', '#titulo-examenes'],
    'tareas': ['#titulo-tareas-estudios', '#titulo-hechas-estudios', '#titulo-anadir-estudios'],
    'asignaturas': ['#titulo-asignaturas', '#titulo-notas'],
    'progreso': ['#titulo-cumplir', '#titulo-entregas-semana'],
    'fuentes': ['#titulo-fuentes', '#titulo-por-revisar-carpetas', '#titulo-novedades-carpetas'],
}


async def probar_subpestanas_estudios(nav):
    """Etapa 7d: Estudios se reparte en cinco subpestañas; cada bloque está solo en la suya, #estudios abre la recordada
    (o Esta semana), la línea de estado y el aviso de filtro salen en todas, los saltos a Fuentes llegan con el foco en su
    sitio y el filtro de asignatura se mantiene al cambiar de subpestaña."""
    abierta = lambda: nav.evaluar('document.querySelector("#contenido [role=tab][aria-selected=true]")?.dataset.subpestana')
    # «Por revisar» solo sale con una carpeta del aula configurada
    await nav.evaluar(f'guardarAjuste({{ carpetaAula: {json.dumps(CARPETA_AULA_INVENTADA)} }})')
    await nav.evaluar(f'localStorage.removeItem("{CLAVE_SUBPESTANA_ESTUDIOS}"); location.hash = "#estudios"; 0')
    await nav.esperar(700)
    titulos = await nav.evaluar('[...document.querySelectorAll("#contenido [role=tab][data-subpestana]")].map(b => b.dataset.subpestana)')
    comprobar('Estudios: cinco subpestañas', titulos == list(TITULOS_POR_SUBPESTANA_ESTUDIOS), str(titulos))
    comprobar('Estudios: #estudios, sin nada recordado, abre «Esta semana»', await abierta() == 'semana')

    # Cada subpestaña tiene sus bloques y ninguno de las otras
    for nombre, propios in TITULOS_POR_SUBPESTANA_ESTUDIOS.items():
        await abrir_subpestana_estudios(nav, nombre)
        ajenos = [bloque for otra, bloques in TITULOS_POR_SUBPESTANA_ESTUDIOS.items() if otra != nombre for bloque in bloques]
        presentes = await nav.evaluar(f'{json.dumps(propios)}.every(b => !!document.querySelector("#panel-subpestana " + b))')
        intrusos = await nav.evaluar(f'{json.dumps(ajenos)}.filter(b => !!document.querySelector(b))')
        comprobar(f'Estudios › {nombre}: sus bloques están y los de las otras subpestañas no', presentes and intrusos == [], str(intrusos))

    # #estudios abre la recordada
    await nav.evaluar('location.hash = "#hoy"; 0')
    await nav.esperar(400)
    await nav.evaluar('location.hash = "#estudios"; 0')
    await nav.esperar(600)
    comprobar('Estudios: #estudios abre la subpestaña recordada', await abierta() == 'fuentes'
              and await nav.evaluar(f'localStorage.getItem("{CLAVE_SUBPESTANA_ESTUDIOS}")') == 'fuentes')

    # La línea de estado y el aviso de filtro salen en las cinco (se elige una asignatura desde Asignaturas y notas)
    await abrir_subpestana_estudios(nav, 'asignaturas')
    await nav.pulsar('.tarjeta-asignatura[data-asignatura="matematicas"]', 500)
    for nombre in TITULOS_POR_SUBPESTANA_ESTUDIOS:
        await abrir_subpestana_estudios(nav, nombre)
        comprobar(f'Estudios › {nombre}: la línea de estado y el aviso «Solo …» salen arriba',
                  await nav.evaluar('!!document.querySelector("#panel-subpestana .linea-estado-fuentes") && !!document.querySelector("#panel-subpestana .aviso-filtro")'))
    # El filtro elegido en Asignaturas y notas sigue al ir a Tareas
    await abrir_subpestana_estudios(nav, 'tareas')
    comprobar('Estudios: el filtro de asignatura se mantiene al ir a Tareas',
              await nav.evaluar('estadoEstudios.asignatura') == 'matematicas' and await nav.evaluar('!!document.querySelector(".aviso-filtro")'))
    await nav.pulsar('[data-accion="quitar-filtro-asignatura"]', 500)
    comprobar('Estudios: «Quitar filtro» lo quita en la subpestaña donde se está', not await nav.evaluar('!!document.querySelector(".aviso-filtro")'))
    comprobar('Estudios: «Quitar filtro» desde Tareas deja el foco en su pestaña', await nav.evaluar('document.activeElement.dataset.claveFoco') == 'subpestana-tareas')
    await abrir_subpestana_estudios(nav, 'asignaturas')
    await nav.pulsar('.tarjeta-asignatura[data-asignatura="matematicas"]', 500)
    await abrir_subpestana_estudios(nav, 'semana')
    await nav.pulsar('[data-accion="quitar-filtro-asignatura"]', 500)
    comprobar('Estudios: «Quitar filtro» desde Esta semana deja el foco en su pestaña', await nav.evaluar('document.activeElement.dataset.claveFoco') == 'subpestana-semana')

    # «ir-a-fuentes» (línea de estado) desde Esta semana: llega a Fuentes con el foco en el título
    await abrir_subpestana_estudios(nav, 'semana')
    await nav.pulsar('[data-accion="ir-a-fuentes"]', 800)
    comprobar('Línea de estado desde Esta semana: abre Fuentes con el foco en «Estado de las fuentes»',
              await abierta() == 'fuentes' and await nav.evaluar('document.activeElement.id') == 'titulo-fuentes')

    # «Archivos por revisar» desde Hoy: se prepara un documento por revisar y se quita al terminar
    await nav.evaluar('''store.set("pendientesCarpetas", "p-subpestanas", { id: "p-subpestanas", idArchivo: "ID-SUBPESTANAS",
        nombre: "Archivo inventado.pdf", ruta: "Asignatura Inventada/Archivo inventado.pdf", detectadoEl: "2030-03-09T10:00:00Z", revisadoEl: null }); 0''')
    await abrir_subpestana_estudios(nav, 'semana')
    await nav.evaluar('location.hash = "#hoy"; 0')
    await nav.esperar(700)
    await nav.pulsar('[data-accion="ir-a-por-revisar"]', 900)
    comprobar('«Archivos por revisar» desde Hoy: abre Fuentes con el foco en «Por revisar»',
              await abierta() == 'fuentes' and await nav.evaluar('document.activeElement.id') == 'titulo-por-revisar-carpetas')
    await nav.evaluar('guardarAjuste({ carpetaAula: null }); store.remove("pendientesCarpetas", "p-subpestanas"); location.hash = "#hoy"; 0')
    await nav.esperar(500)


async def probar_avisos_de_subpestanas_estudios(nav):
    """Contadores de Estudios con un día simulado: examen cerca (Esta semana), vencidas y por confirmar (Tareas), archivos por
    revisar y parejas «¿Es la misma tarea?» (Fuentes). Progreso y Asignaturas no llevan contador."""
    hoy = '2026-11-04'
    cerca = await nav.evaluar('valorAjuste("diasExamenCerca")')
    lejos = cerca + 5
    tareas = [tarea('e1', await nav.evaluar(f'sumarDias("{hoy}", {cerca})'), categoria='estudios', tipo='examen'),
              tarea('e2', await nav.evaluar(f'sumarDias("{hoy}", {lejos})'), categoria='estudios', tipo='examen'),
              tarea('v', '2026-11-02', categoria='estudios', origen='mia'),
              tarea('pc', '2026-11-01', categoria='estudios', origen='excel', tipo='entrega'),
              tarea('mia', '2026-11-20', categoria='estudios', origen='mia', titulo='Mía'),
              tarea('fuente', '2026-11-20', categoria='estudios', origen='canvas', posibleMismaQue='mia')]
    pendientes = [{'id': 'p1', 'detectadoEl': '2026-11-03T10:00:00'}, {'id': 'p2', 'detectadoEl': '2026-11-03T10:00:00', 'revisadoEl': '2026-11-04T09:00:00'}]
    datos = json.dumps({'tasks': tareas, 'asignaturas': [], 'pendientesCarpetas': pendientes})
    cuentas = await nav.evaluar(f'contarAvisosDeSubpestanas("estudios", {datos}, "{hoy}")')
    comprobar('Avisos de Estudios: Esta semana = 1 examen cerca, Tareas = vencida + por confirmar, Fuentes = 1 por revisar + 1 pareja',
              cuentas == {'semana': 1, 'tareas': 2, 'asignaturas': 0, 'progreso': 0, 'fuentes': 2}, str(cuentas))
