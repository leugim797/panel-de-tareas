"""Pruebas de la sección Hoy (Etapa 7b). Solo usan las ayudas comunes (pruebas/ayudas.py), nunca las
de otra sección. Se lanzan desde pruebas/prueba_navegador.py, en su orden."""
from ayudas import *  # comprobar, Navegador, constantes y ayudas comunes


async def abrir_subpestana_hoy(nav, subpestana, espera=500):
    """Hoy se reparte en subpestañas (ahora, proximas, semana): antes de mirar un bloque se abre la suya."""
    await nav.evaluar(f'location.hash = "#hoy/{subpestana}"; 0')
    await nav.esperar(espera)


async def probar_logica_hoy(nav):
    hoy = '2026-11-04'  # miércoles; se pasa como parámetro, el panel no lo tiene escrito
    def dia(desplazamiento):
        return f'sumarDias("{hoy}", {desplazamiento})'
    fechas = {d: await nav.evaluar(dia(d)) for d in range(-5, 8)}

    # Foco propuesto
    con_vencidas = [tarea('v2', fechas[-2]), tarea('v5', fechas[-5]), tarea('hoy', fechas[0]), tarea('hecha', fechas[-5], True)]
    propuesta = await nav.evaluar(f'calcularFocoPropuesto({json.dumps(con_vencidas)})?.id')
    comprobar('Foco: la vencida más antigua (ignora las hechas)', propuesta == 'v5', propuesta)
    sin_vencidas = [tarea('lejos', fechas[6]), tarea('cerca', fechas[1]), tarea('sinfecha')]
    propuesta = await nav.evaluar(f'calcularFocoPropuesto({json.dumps(sin_vencidas)})?.id')
    comprobar('Foco: sin vencidas, la de fecha más cercana', propuesta == 'cerca', propuesta)
    propuesta = await nav.evaluar(f'calcularFocoPropuesto({json.dumps([tarea("a"), tarea("b")])})')
    comprobar('Foco: sin tareas con fecha, ninguna', propuesta is None)
    cumplido = [tarea('serie', fechas[3], repetir={'cada': 3, 'unidad': 'dias'}), tarea('copia', fechas[0], True, serieId='serie', fechaHecha=hoy)]
    estado = await nav.evaluar(f'calcularEstadoFoco({json.dumps(cumplido)}, {{ id: "{hoy}", confirmado: true, tareaElegidaId: "serie" }}, "{hoy}")')
    comprobar('Foco confirmado de una repetida hecha hoy: cumplido', estado['cumplido'] and estado['confirmado'])

    # Para hoy y Próximos días: límites
    lista = [tarea('ayer', fechas[-1]), tarea('hoy', fechas[0]), tarea('manana', fechas[1]), tarea('sin'),
             tarea('hecha', fechas[0], True), tarea('repetida', fechas[0], repetir={'cada': 2, 'unidad': 'dias'}),
             tarea('dia5', fechas[5]), tarea('dia6', fechas[6])]
    proximas = await nav.evaluar(f'calcularProximosDias({json.dumps(lista)}, "{hoy}")')
    comprobar('Próximas tareas: las vencidas van en su grupo, la más antigua primero', [t['id'] for t in proximas['vencidas']] == ['ayer'], str(proximas['vencidas']))
    fechas_proximas = [d['fecha'] for d in proximas['dias']]
    ids_proximos = sorted(t['id'] for d in proximas['dias'] for t in d['tareas'])
    comprobar('Próximas tareas: de hoy a dentro de 5 días', fechas_proximas == [fechas[d] for d in range(0, 6)], str(fechas_proximas))
    comprobar('Próximas tareas: hoy y los 5 días, sin el día 6, sin hechas ni sin fecha', ids_proximos == ['dia5', 'hoy', 'manana', 'repetida'], str(ids_proximos))
    siete = await nav.evaluar(f'calcularProximosDias({json.dumps(lista)}, "{hoy}", 7).dias.length')
    comprobar('Próximas tareas: el número de días es el que se pide (7 + hoy)', siete == 8, str(siete))

    # Racha y semana de los hábitos
    async def racha(desplazamientos):
        marcas = json.dumps([fechas[d] for d in desplazamientos])
        return await nav.evaluar(f'calcularRacha(new Set({marcas}), "{hoy}")')
    comprobar('Racha: hoy, ayer y anteayer = 3', await racha([0, -1, -2]) == 3)
    comprobar('Racha: hoy aún sin marcar no la rompe (ayer y anteayer = 2)', await racha([-1, -2]) == 2)
    comprobar('Racha: con un hueco ayer = 0', await racha([-2, -3]) == 0)
    semana = await nav.evaluar(f'contarSemanaHabito(new Set(["{fechas[-2]}", "{fechas[0]}", "{fechas[2]}"]), calcularSemana("{hoy}"), "{hoy}")')
    comprobar('Semana del hábito un miércoles: 2 de 3 (no cuenta días futuros)', semana == {'cumplidos': 2, 'transcurridos': 3}, str(semana))
    domingo = await nav.evaluar(f'sumarDias("{hoy}", 4)')
    semana_domingo = await nav.evaluar(f'contarSemanaHabito(new Set(), calcularSemana("{domingo}"), "{domingo}")')
    comprobar('Semana del hábito un domingo: 7 días transcurridos', semana_domingo['transcurridos'] == 7)
    # Se cuenta antes y después: los datos de ejemplo se mueven con el día real y pueden tener ya una marca ese día
    contar_marcas = f'store.list("habitosMarcas").then(l => l.filter(m => m.fecha === "{fechas[1]}" && m.habitoId === "agua").length)'
    marcas_antes = await nav.evaluar(contar_marcas)
    comprobar('Hábitos: no deja marcar un día futuro', await nav.evaluar(f'alternarMarcaHabito("agua", "{fechas[1]}", "{hoy}")') is False
              and await nav.evaluar(contar_marcas) == marcas_antes)
    comprobar('Hábitos: los guardados no duplican a los decididos', await nav.evaluar('listarHabitos([{ id: "agua", nombre: "Beber agua" }]).length') == 2)

    # Gráfica: días futuros con null (guion), empate gana el primero
    hechas = [tarea('l', hecha=True, fechaHecha=fechas[-2]), tarea('m', hecha=True, fechaHecha=fechas[-1]),
              tarea('m2', hecha=True, fechaHecha=fechas[-1]), tarea('x', hecha=True, fechaHecha=fechas[0]),
              tarea('x2', hecha=True, fechaHecha=fechas[0]), tarea('pendiente', fechas[0])]
    conteos = await nav.evaluar(f'contarHechasPorDia({json.dumps(hechas)}, calcularSemana("{hoy}"), "{hoy}")')
    comprobar('Gráfica: conteo por día y null en los días por llegar', conteos == [1, 2, 2, None, None, None, None], str(conteos))
    resumen = await nav.evaluar(f'resumirSemana({json.dumps(conteos)})')
    comprobar('Gráfica: total y mejor día (empate → el primero)', resumen == {'total': 5, 'posicionMejorDia': 1}, str(resumen))


async def probar_bloques_hoy(nav, carpeta):
    await abrir_subpestana_hoy(nav, 'ahora')
    hoy = await nav.evaluar('obtenerHoy()')

    # Foco: propuesta, confirmar, elegir otra, cumplido, día nuevo
    propuesta = await nav.evaluar('store.list("tasks").then(l => calcularFocoPropuesto(l).titulo)')
    comprobar('Foco: muestra la propuesta', await nav.texto('.foco-titulo') == propuesta and 'propuesta' in await nav.texto('#titulo-foco'), propuesta)
    await nav.pulsar('[data-accion="confirmar-foco"]', 600)
    documento = await nav.evaluar(f'store.get("foco", "{hoy}")')
    comprobar('Foco: «Confirmar» guarda el documento del día', documento and documento['confirmado'] and documento['tareaElegidaId'] == documento['tareaPropuestaId'])
    comprobar('Foco: tras confirmar, el foco pasa a «Elegir otra»', await nav.evaluar('document.activeElement.dataset.claveFoco') == 'elegir-otro-foco'
              and not await nav.se_ve('[data-accion="confirmar-foco"]'))
    await nav.pulsar('[data-accion="elegir-otro-foco"]', 500)
    comprobar('Foco: «Elegir otra» enseña el desplegable con el foco', await nav.evaluar('document.activeElement.id') == 'foco-elegida')
    await nav.evaluar('document.querySelector("#foco-elegida").value = "t03"; document.querySelector("#form-foco").requestSubmit()')
    await nav.esperar(600)
    comprobar('Foco: elegir otra guarda la elegida', await nav.evaluar(f'store.get("foco", "{hoy}").then(d => d.tareaElegidaId)') == 't03'
              and await nav.texto('.foco-titulo') == 'Examen Unidad 2')
    await nav.evaluar(f'marcarTareaHecha("t03", "{hoy}")')
    await nav.esperar(500)
    comprobar('Foco: al hacer la tarea, «Foco cumplido»', 'Foco cumplido' in await nav.texto('.tarjeta-foco') and await nav.evaluar('!!document.querySelector(".foco-hecho")'))
    manana = await nav.evaluar('sumarDias(obtenerHoy(), 1)')
    await nav.evaluar(f'simularHoy("{manana}")')
    await nav.esperar(500)
    comprobar('Foco: cada día empieza de cero (y se conserva el de ayer)', 'propuesta' in await nav.texto('#titulo-foco')
              and await nav.evaluar(f'store.get("foco", "{hoy}").then(d => !!d)'))
    await nav.evaluar('simularHoy(null)')
    await nav.esperar(500)

    # Bandeja: vacía, guardar, clasificar y cancelar, clasificar y guardar
    await abrir_subpestana_hoy(nav, 'proximas')
    await nav.evaluar('document.querySelector("#form-bandeja").requestSubmit()')
    await nav.esperar(300)
    comprobar('Bandeja: nota vacía muestra error', await nav.se_ve('#error-bandeja'))
    await nav.evaluar('document.querySelector("#bandeja-texto").value = "Mirar una funda para el Rutas"; document.querySelector("#form-bandeja").requestSubmit()')
    await nav.esperar(600)
    nota = await nav.evaluar('store.list("bandeja").then(l => l[0])')
    comprobar('Bandeja: nota guardada con fecha y origen PC', nota and nota['texto'] == 'Mirar una funda para el Rutas' and nota['origen'] == 'pc' and nota['creada'] == hoy, str(nota))
    comprobar('Bandeja: el foco sigue en el campo para apuntar otra', await nav.evaluar('document.activeElement.id') == 'bandeja-texto')
    selector_clasificar = f'[data-nota-id="{nota["id"]}"]'
    await nav.pulsar(selector_clasificar, 400)
    comprobar('Clasificar: el texto pasa al formulario del cajón', await nav.evaluar('document.querySelector("#nueva-titulo").value') == nota['texto'] and await nav.se_ve('#aviso-clasificar'))
    await nav.pulsar('[data-accion="cancelar-clasificar"]', 400)
    comprobar('Clasificar y cancelar: la nota sigue en la bandeja', await nav.evaluar('store.list("bandeja").then(l => l.length)') == 1
              and await nav.evaluar('document.querySelector("#nueva-titulo").value') == '' and not await nav.se_ve('#aviso-clasificar'))
    await nav.pulsar(selector_clasificar, 400)
    await nav.pulsar('#cerrar-cajon', 300)
    comprobar('Clasificar y cerrar el cajón: la nota sigue en la bandeja', await nav.evaluar('store.list("bandeja").then(l => l.length)') == 1)
    await nav.pulsar(selector_clasificar, 400)
    await nav.pulsar('#opciones-categoria input[value="hogar"]', 100)
    await nav.evaluar('document.querySelector("#form-nueva-tarea").requestSubmit()')
    await nav.esperar(600)
    comprobar('Clasificar y guardar: la nota sale y es una tarea de Hogar',
              await nav.evaluar('store.list("bandeja").then(l => l.length)') == 0
              and await nav.evaluar(f'store.list("tasks").then(l => l.some(t => t.titulo === {json.dumps(nota["texto"])} && t.categoria === "hogar"))'))

    # Para hoy: sin nada elegido invita a elegir; al copiar sale con casilla y se puede marcar conservando el foco
    await abrir_subpestana_hoy(nav, 'ahora')
    comprobar('Para hoy: sin nada elegido, invita a elegir en «Próximas tareas»',
              await nav.evaluar('document.querySelectorAll("[data-lista=para-hoy] .fila-tarea").length') == 0
              and 'Próximas tareas' in await texto_de(nav, '[data-lista=para-hoy]'))
    boton_copiar = '[data-accion="copiar-para-hoy"]'
    await abrir_subpestana_hoy(nav, 'proximas')
    elegida = await nav.evaluar(f'document.querySelector({json.dumps(boton_copiar)}).dataset.elemento')
    await nav.evaluar(f'document.querySelector({json.dumps(boton_copiar)}).focus()')  # pulsar() hace clic sin dar el foco
    await nav.pulsar(boton_copiar, 700)
    selector_elegida = f'[data-clave-foco="para-hoy-{elegida}"]'
    boton_pasa_a_en_para_hoy = (await texto_de(nav, selector_elegida)).strip() == 'En Para hoy' \
        and await nav.evaluar('document.activeElement.textContent.trim()') == 'En Para hoy'
    await abrir_subpestana_hoy(nav, 'ahora')
    comprobar('Próximas tareas: «Para hoy» la copia y el botón pasa a «En Para hoy» sin perder el foco',
              boton_pasa_a_en_para_hoy and await nav.evaluar('document.querySelectorAll("[data-lista=para-hoy] .fila-tarea").length') == 1)
    await nav.evaluar('document.querySelector("[data-lista=para-hoy] input").focus()')
    await nav.pulsar('[data-lista=para-hoy] input', 700)
    comprobar('Para hoy: marcarla la deja visible, marcada y bloqueada (con «Hecha»)',
              await nav.evaluar('document.querySelector("[data-lista=para-hoy] input").checked') is True
              and await nav.evaluar('document.querySelector("[data-lista=para-hoy] input").disabled') is True
              and 'Hecha' in await texto_de(nav, '[data-lista=para-hoy]'))

    # Próximas tareas: hoy y 5 días
    await abrir_subpestana_hoy(nav, 'proximas')
    comprobar('Próximas tareas: hoy y 5 días más', await nav.evaluar('document.querySelectorAll(".dia-proximo:not(.dia-vencidas)").length') == 6
              and (await nav.texto('.dia-proximo:not(.dia-vencidas) .dia-proximo-nombre')).startswith('Hoy · '))

    # Hábitos: marcar y desmarcar hoy
    await abrir_subpestana_hoy(nav, 'semana')
    selector_marcar = '[data-clave-foco="marcar-hoy-guitarra"]'
    texto_antes = await nav.texto(selector_marcar)
    await nav.pulsar(selector_marcar, 500)
    marcado = await nav.evaluar(f'store.list("habitosMarcas").then(l => l.some(m => m.habitoId === "guitarra" && m.fecha === "{hoy}"))')
    comprobar('Hábitos: «Marcar hoy» guarda la marca y cambia el botón', marcado and texto_antes == 'Marcar hoy' and await nav.texto(selector_marcar) == 'Desmarcar hoy')
    comprobar('Hábitos: el día de hoy queda pulsado (aria-pressed)', await nav.evaluar(f'document.querySelector(\'[data-clave-foco="habito-guitarra-{hoy}"]\').getAttribute("aria-pressed")') == 'true')
    await nav.pulsar(selector_marcar, 500)
    comprobar('Hábitos: volver a pulsar lo desmarca', not await nav.evaluar(f'store.list("habitosMarcas").then(l => l.some(m => m.habitoId === "guitarra" && m.fecha === "{hoy}"))'))
    # Margen de medio píxel: el navegador a veces mide 43,99997 px en una caja de 44 px (redondeo, no un fallo)
    pequenos = await nav.evaluar(f'[...document.querySelectorAll(".dia-habito")].filter(b => b.getBoundingClientRect().height < {TOQUE_MINIMO_PX} - 0.5).length')
    comprobar(f'Hábitos: días de al menos {TOQUE_MINIMO_PX} px', pequenos == 0)

    # Gráfica: hoy cuenta lo hecho; un miércoles simulado enseña guiones en los días por llegar
    hechas_hoy = await nav.evaluar('leerTareasYPasos().then(l => l.filter(t => t.hecha && t.fechaHecha === obtenerHoy()).length)')
    comprobar('Gráfica: la tabla accesible cuenta lo hecho hoy', str(hechas_hoy) in await nav.evaluar(f'[...document.querySelectorAll(".solo-lector table tr")][posicionEnSemana(obtenerHoy())].textContent'), str(hechas_hoy))
    miercoles = await nav.evaluar('calcularSemana(obtenerHoy())[2]')
    await nav.evaluar(f'simularHoy("{miercoles}")')
    await nav.esperar(500)
    comprobar('Gráfica: los días por llegar salen con guion, no con 0', await nav.evaluar('[...document.querySelectorAll(".grafica-valor")].filter(t => t.textContent === "–").length') == 4)
    comprobar('Un miércoles no sale el aviso del domingo', not await nav.evaluar('!!document.querySelector("[data-accion=empezar-revision]")'))
    domingo = await nav.evaluar('calcularSemana(obtenerHoy())[6]')
    await nav.evaluar(f'simularHoy("{domingo}")')
    await nav.esperar(500)
    comprobar('El domingo sale el aviso de la revisión semanal', await nav.evaluar('!!document.querySelector("[data-accion=empezar-revision]")'))
    await nav.evaluar('simularHoy(null)')
    await nav.esperar(500)

    huecos = await nav.evaluar('[...document.querySelectorAll(".hueco h2")].map(h => h.textContent)')
    comprobar('Resúmenes de Estudios y Proyectos: ya no son huecos', 'Estudios' not in huecos and 'Proyectos' not in huecos
              and await nav.evaluar('!!document.querySelector("#titulo-resumen-estudios")'), str(huecos))
    comprobar('Resumen de Hogar: ya no es un hueco', 'Hogar' not in huecos and await nav.evaluar('!!document.querySelector("#titulo-resumen-hogar")'))
    await nav.captura(os.path.join(carpeta, 'hoy-bloques.png'))


async def probar_borrar_nota_bandeja(nav):
    """(4) Cada nota de la bandeja se puede borrar sin clasificarla, con «Deshacer»."""
    await nav.evaluar('location.hash = "#hoy/proximas"')
    nota = {'id': 'nota-6a', 'texto': 'Nota para borrar', 'creada': '2026-11-01', 'origen': 'movil'}
    await nav.evaluar(f'store.set("bandeja", "nota-6a", {json.dumps(nota)})')
    await nav.esperar(600)
    borrar = '[data-accion="borrar-nota"][data-nota-id="nota-6a"]'
    comprobar('Bandeja: cada nota tiene «Borrar» con nombre accesible', await nav.se_ve(borrar)
              and await nav.evaluar(f'document.querySelector({json.dumps(borrar)}).getAttribute("aria-label")') == 'Borrar «Nota para borrar»')
    alto = await nav.evaluar(f'document.querySelector({json.dumps(borrar)}).getBoundingClientRect().height')
    comprobar(f'Bandeja: «Borrar» mide al menos {TOQUE_MINIMO_PX} px', alto >= TOQUE_MINIMO_PX, str(alto))
    await nav.pulsar(borrar, 600)
    comprobar('Bandeja: «Borrar» quita la nota', await nav.evaluar('store.get("bandeja", "nota-6a")') is None
              and not await nav.evaluar(f'!!document.querySelector({json.dumps(borrar)})'))
    comprobar('Bandeja: aparece «Deshacer»', await nav.se_ve('#notificacion-accion') and await nav.texto('#notificacion-accion') == 'Deshacer')
    await nav.pulsar('#notificacion-accion', 600)
    comprobar('Bandeja: «Deshacer» devuelve la nota tal cual', await nav.evaluar('store.get("bandeja", "nota-6a")') == nota)
    # Borrar la nota que se está clasificando cancela la clasificación
    await nav.pulsar('[data-accion="clasificar-nota"][data-nota-id="nota-6a"]', 400)
    comprobar('Bandeja: clasificando la nota', await nav.se_ve('#aviso-clasificar'))
    await nav.pulsar(borrar, 600)
    comprobar('Bandeja: borrar la nota que se clasifica cancela la clasificación',
              not await nav.se_ve('#aviso-clasificar') and await nav.evaluar('notaEnClasificacion') is None
              and await nav.evaluar('document.querySelector("#nueva-titulo").value') == '')
    await nav.evaluar('document.querySelector("#notificacion").hidden = true')


async def probar_por_confirmar_hoy(nav):
    """Etapa 4: las entregas y tareas del Excel o de Canvas con la fecha pasada no se dan por hechas: salen «por
    confirmar» en Hoy («Sí, la hice» / «No», con «Deshacer») y no cuentan como vencidas, foco ni hechas por día."""
    hoy = '2026-11-04'
    ayer, hace_tres, manana = (dia_mas(hoy, n) for n in (-1, -3, 1))
    def por_fuente(id, fecha=None, hecha=False, **otros):
        return tarea(id, fecha, hecha, **{'categoria': 'estudios', 'origen': 'excel', 'tipo': 'entrega', **otros})

    # Regla 1 y 2: quién queda por confirmar (función del núcleo, con la fecha como parámetro)
    casos = [
        ('entrega del Excel pasada', por_fuente('a', ayer), True),
        ('tarea de Canvas pasada (sin tipo = tarea)', tarea('b', ayer, origen='canvas', categoria='estudios'), True),
        ('el mismo día: se marca a mano, no se pregunta', por_fuente('c', hoy), False),
        ('futura', por_fuente('d', manana), False),
        ('examen pasado: se marca solo', por_fuente('e', ayer, tipo='examen'), False),
        ('evento pasado: se marca solo', por_fuente('f', ayer, tipo='evento'), False),
        ('práctica del Excel', por_fuente('g', ayer, hojaOrigen='practicas'), False),
        ('tarea propia', por_fuente('h', ayer, origen='mia'), False),
        ('ya hecha', por_fuente('i', ayer, True, fechaHecha=ayer), False),
        ('marcada sola antes (autoCompletada)', por_fuente('j', ayer, autoCompletada=True), False),
        ('respondida «No»', por_fuente('k', ayer, confirmacion='no'), False),
        ('sin fecha', por_fuente('l'), False),
    ]
    for nombre, datos, esperado in casos:
        resultado = await nav.evaluar(f'estaPorConfirmar({json.dumps(datos)}, "{hoy}")')
        comprobar(f'Por confirmar: {nombre}', resultado is esperado, str(resultado))

    # Regla 3: fuera de «Para hoy» (vencidas) y del foco; la vencida de verdad sí cuenta
    lista = [por_fuente('antigua', hace_tres), por_fuente('ayer', ayer), por_fuente('no', hace_tres, confirmacion='no'), tarea('hoy', hoy)]
    ids = lambda expresion: nav.evaluar(f'({expresion}).map(t => t.id).join()')
    proximas = await nav.evaluar(f'calcularProximosDias({json.dumps(lista)}, "{hoy}")')
    comprobar('Por confirmar: «Próximas tareas» no las incluye (sí la respondida «No» y la de hoy)',
              [t['id'] for t in proximas['vencidas']] + [t['id'] for t in proximas['dias'][0]['tareas']] == ['no', 'hoy'], str(proximas))
    comprobar('Por confirmar: la lista de Hoy, de la más antigua a la más reciente',
              await ids(f'calcularPorConfirmar({json.dumps(lista)}, "{hoy}")') == 'antigua,ayer')
    foco = await nav.evaluar(f'calcularFocoPropuesto({json.dumps(lista)}, "{hoy}")?.id')
    comprobar('Por confirmar: el foco propuesto es la vencida respondida «No», no una por confirmar', foco == 'no', str(foco))
    hechas = await nav.evaluar(f'contarHechasPorDia({json.dumps(lista)}, calcularSemana("{hoy}"), "{hoy}")')
    comprobar('Por confirmar: no cuenta en las hechas por día', sum(n or 0 for n in hechas) == 0, str(hechas))

    # La tarjeta, con datos reales y el día simulado
    copia = await guardar_colecciones(nav)
    await nav.evaluar('Promise.all([...["tasks", "foco"]].map(c => store.list(c).then(l => Promise.all(l.map(d => store.remove(c, d.id))))))')
    await nav.evaluar(f'simularHoy("{hoy}")')
    await abrir_subpestana_hoy(nav, 'ahora', 700)
    comprobar('Por confirmar: sin ninguna, no sale la tarjeta', not await nav.se_ve('#titulo-por-confirmar'))
    for id, titulo, fecha in (('pc-1', 'Entrega A de prueba', hace_tres), ('pc-2', 'Entrega B de prueba', ayer)):
        await nav.evaluar(f'store.set("tasks", "{id}", {json.dumps(por_fuente(id, fecha, titulo=titulo))})')
    await nav.esperar(700)
    comprobar('Por confirmar: con dos, sale «Por confirmar (2)» debajo del foco',
              await nav.texto('#titulo-por-confirmar') == 'Por confirmar (2)'
              and await nav.evaluar('document.querySelector("#titulo-foco").closest("section").nextElementSibling.contains(document.querySelector("#titulo-por-confirmar"))'))
    fuera_del_foco = 'Entrega A' not in await texto_de(nav, '[aria-labelledby=titulo-foco]')
    await abrir_subpestana_hoy(nav, 'proximas')
    fuera_de_proximas = 'Entrega A' not in await texto_de(nav, '[aria-labelledby=titulo-proximos]')
    await abrir_subpestana_hoy(nav, 'ahora')
    comprobar('Por confirmar: salen fuera de «Próximas tareas» y del foco', fuera_de_proximas and fuera_del_foco)
    # Margen de medio píxel: el navegador a veces mide 43,99997 px en una caja de 44 px (redondeo, no un fallo)
    altos = await nav.evaluar(f'[...document.querySelectorAll(".fila-por-confirmar .boton")].filter(b => b.getBoundingClientRect().height < {TOQUE_MINIMO_PX} - 0.5).length')
    comprobar(f'Por confirmar: «Sí, la hice» y «No» miden al menos {TOQUE_MINIMO_PX} px', altos == 0 and await nav.evaluar('document.querySelectorAll(".fila-por-confirmar .boton").length') == 4)

    # El cajón: la por confirmar no sale «Vencida» ni con casilla (se responde en Hoy)
    fila_cajon = await nav.evaluar('[...document.querySelectorAll("#lista-pendientes .fila-tarea")].find(f => f.textContent.includes("Entrega A de prueba"))?.outerHTML || ""')
    comprobar('Cajón: una por confirmar enseña «Por confirmar», sin «Vencida» y sin casilla',
              'Por confirmar' in fila_cajon and 'Vencida' not in fila_cajon and 'type="checkbox"' not in fila_cajon, fila_cajon[:300])

    # Regla 4: «Sí, la hice» = hecha el día de su fecha, a tiempo; y «Deshacer»
    previa = await nav.evaluar('store.get("tasks", "pc-1")')
    comprobar('Antes de responder no está hecha ni a tiempo', not previa['hecha'] and 'fechaHecha' not in previa and 'aTiempo' not in previa, str(previa))
    await nav.pulsar('[data-accion="confirmar-hecha"][data-tarea="pc-1"]', 700)
    sola = await nav.evaluar('store.get("tasks", "pc-1")')
    comprobar('«Sí, la hice»: hecha con fechaHecha = su fecha y a tiempo',
              sola['hecha'] and sola['fechaHecha'] == hace_tres and sola['aTiempo'] is True and 'autoCompletada' not in sola, str(sola))
    comprobar('«Sí, la hice»: la tarjeta pasa a (1) y el foco va a la siguiente pregunta',
              await nav.texto('#titulo-por-confirmar') == 'Por confirmar (1)'
              and await nav.evaluar('document.activeElement.dataset.claveFoco') == 'confirmar-si-pc-2')
    comprobar('«Sí, la hice»: ofrece «Deshacer»', await nav.texto('#notificacion-accion') == 'Deshacer')
    await nav.pulsar('#notificacion-accion', 700)
    vuelta = await nav.evaluar('store.get("tasks", "pc-1")')
    comprobar('«Deshacer» tras «Sí»: vuelve a estar por confirmar, sin restos de hecha',
              not vuelta['hecha'] and 'fechaHecha' not in vuelta and await nav.texto('#titulo-por-confirmar') == 'Por confirmar (2)', str(vuelta))

    # Regla 5: «No» = sigue pendiente y vencida; al marcarla después cuenta con retraso
    await nav.pulsar('[data-accion="confirmar-no"][data-tarea="pc-1"]', 700)
    no = await nav.evaluar('store.get("tasks", "pc-1")')
    comprobar('«No»: guarda la respuesta y sigue pendiente (y ahora sí cuenta como vencida)', not no['hecha'] and no['confirmacion'] == 'no'
              and await nav.evaluar(f'estaVencida({json.dumps(no)}, "{hoy}") && !estaPorConfirmar({json.dumps(no)}, "{hoy}")') is True, str(no))
    fila_no = await nav.evaluar('[...document.querySelectorAll("#lista-pendientes .fila-tarea")].find(f => f.textContent.includes("Entrega A de prueba"))?.outerHTML || ""')
    comprobar('Cajón: tras «No» vuelve a salir «Vencida» y con casilla', 'Vencida' in fila_no and 'type="checkbox"' in fila_no, fila_no[:300])
    sale_de_por_confirmar = await nav.texto('#titulo-por-confirmar') == 'Por confirmar (1)'
    es_el_foco = 'Entrega A' in await texto_de(nav, '[aria-labelledby=titulo-foco]')
    await abrir_subpestana_hoy(nav, 'proximas')
    pasa_a_vencidas = 'Entrega A' in await texto_de(nav, '.dia-vencidas')
    await abrir_subpestana_hoy(nav, 'ahora')
    comprobar('«No»: sale de «Por confirmar» y pasa a «Vencidas» de «Próximas tareas» (y es el foco propuesto)',
              sale_de_por_confirmar and pasa_a_vencidas and es_el_foco)
    await nav.pulsar('#notificacion-accion', 700)
    comprobar('«Deshacer» tras «No»: vuelve a estar por confirmar', 'confirmacion' not in await nav.evaluar('store.get("tasks", "pc-1")')
              and await nav.texto('#titulo-por-confirmar') == 'Por confirmar (2)')
    await nav.pulsar('[data-accion="confirmar-no"][data-tarea="pc-1"]', 700)
    # Foco: al responder «No» a la última fila la tarjeta desaparece y el foco no puede quedarse en el cuerpo
    await nav.pulsar('[data-accion="confirmar-no"][data-tarea="pc-2"]', 700)
    comprobar('«No» a la última fila: la tarjeta desaparece y el foco va al título de la página (no al cuerpo)',
              not await nav.se_ve('#titulo-por-confirmar') and await nav.evaluar('document.activeElement.dataset.claveFoco') == 'titulo-hoy',
              await nav.evaluar('document.activeElement.tagName'))
    await nav.evaluar(f'marcarTareaHecha("pc-1", "{hoy}")')
    tarde = await nav.evaluar('store.get("tasks", "pc-1")')
    comprobar('«No» y marcarla después: hecha hoy y con retraso (aTiempo = false)', tarde['hecha'] and tarde['fechaHecha'] == hoy and tarde['aTiempo'] is False, str(tarde))

    # Regla 7: una que se marcó sola antes no cambia
    await nav.evaluar(f'store.set("tasks", "pc-3", {json.dumps(por_fuente("pc-3", hace_tres, True, titulo="Marcada sola antes", fechaHecha=hace_tres, aTiempo=True, autoCompletada=True))})')
    await nav.esperar(500)
    antigua = await nav.evaluar('store.get("tasks", "pc-3")')
    comprobar('Una marcada sola antes se queda hecha y fuera de «Por confirmar»', antigua['hecha'] and antigua['autoCompletada']
              and 'Marcada sola' not in await texto_de(nav, '#titulo-por-confirmar'), str(antigua))

    await restaurar_colecciones(nav, copia)
    await nav.evaluar('simularHoy(null); document.querySelector("#notificacion").hidden = true')
    await nav.esperar(400)


async def probar_para_hoy(nav):
    """Etapa 5: «Para hoy» solo muestra lo elegido en «Próximas tareas»; a medianoche lo no hecho pasa a «de ayer»."""
    hoy = '2026-11-04'
    manana, pasado, dentro_de_ocho = (dia_mas(hoy, n) for n in (1, 2, 8))
    hace_tres = dia_mas(hoy, -3)
    LISTA = '[data-lista=para-hoy]'
    filas = LISTA + ' .fila-tarea'
    docs = lambda: nav.evaluar('store.list("paraHoy")')
    cuantas = lambda: nav.evaluar(f'document.querySelectorAll({json.dumps(filas)}).length')
    async def ir_a_hoy(dia, subpestana='ahora'):
        await nav.evaluar(f'simularHoy("{dia}"); location.hash = "#hoy/{subpestana}"; 0')
        await nav.esperar(800)

    copia = await guardar_colecciones(nav)
    await nav.evaluar('Promise.all(["tasks", "foco", "paraHoy"].map(c => store.list(c).then(l => Promise.all(l.map(d => store.remove(c, d.id))))))')
    for datos in (tarea('pa', hoy), tarea('pb', manana), tarea('pv', hace_tres), tarea('pl', dentro_de_ocho),
                  tarea('pr', hoy, repetir={'cada': 2, 'unidad': 'dias'}), tarea('pc', manana)):
        await nav.evaluar(f'store.set("tasks", "{datos["id"]}", {json.dumps({**datos, "origen": "mia"})})')
    await ir_a_hoy(hoy)

    # Regla 2: sin nada elegido, «Para hoy» invita a elegir
    comprobar('Para hoy: sin nada elegido no hay filas y se invita a elegir en «Próximas tareas»',
              await cuantas() == 0 and 'Próximas tareas' in await texto_de(nav, '[data-lista=para-hoy]') and await docs() == [])

    # Regla 1: «Vencidas» en rojo y primero; hoy y N días; el selector cambia el ajuste
    await abrir_subpestana_hoy(nav, 'proximas')
    nombres = await nav.evaluar('[...document.querySelectorAll("[aria-labelledby=titulo-proximos] .dia-proximo-nombre")].map(n => n.textContent.trim())')
    comprobar('Próximas tareas: primero «Vencidas (1)», después hoy y los 5 días siguientes',
              nombres[0].endswith('Vencidas (1)') and nombres[1].startswith('Hoy · ') and len(nombres) == 7, str(nombres))
    comprobar('Próximas tareas: «Vencidas» lleva icono y lleva la tarea vencida',
              await nav.evaluar('!!document.querySelector(".dia-vencidas .dia-proximo-nombre.fecha-vencida svg")')
              and 'pv' in await texto_de(nav, '.dia-vencidas'))
    # Lo vencido va en rojo de token (--rojo-texto sobre --rojo-suave) con ⚠ y la palabra «Vencida»; nunca solo color
    rojo = await nav.evaluar('''(() => { const nombre = document.querySelector(".dia-vencidas .dia-proximo-nombre.fecha-vencida");
        const sonda = document.createElement("i"); sonda.style.color = "var(--rojo-texto)"; sonda.style.backgroundColor = "var(--rojo-suave)"; document.body.append(sonda);
        const esperado = getComputedStyle(sonda); const real = getComputedStyle(nombre);
        const resultado = { color: real.color === esperado.color, fondo: real.backgroundColor === esperado.backgroundColor, icono: !!nombre.querySelector("svg"), palabra: nombre.textContent.includes("Vencida") };
        sonda.remove(); return resultado; })()''')
    comprobar('Vencidas: rojo de token (texto y fondo suave) con ⚠ y la palabra «Vencida»', all(rojo.values()), str(rojo))
    comprobar('Próximas tareas: el selector ofrece 3, 5, 7 y 14 días con el ajuste elegido', await nav.evaluar('[...document.querySelectorAll("#dias-proximos option")].map(o => o.value).join()') == '3,5,7,14'
              and await nav.evaluar('document.querySelector("#dias-proximos").value') == '5' and 'pl' not in await texto_de(nav, '[aria-labelledby=titulo-proximos]'))
    await nav.evaluar('document.querySelector("#dias-proximos").value = "14"; document.querySelector("#dias-proximos").dispatchEvent(new Event("change", { bubbles: true }))')
    await nav.esperar(800)
    comprobar('Próximas tareas: elegir 14 días guarda el ajuste y enseña lo de dentro de ocho días',
              await nav.evaluar('valorAjuste("diasProximosHoy")') == 14 and 'pl' in await texto_de(nav, '[aria-labelledby=titulo-proximos]')
              and await nav.evaluar('document.querySelector("#dias-proximos").value') == '14')
    await nav.evaluar('guardarValoresAjustes({ diasProximosHoy: 5 })')

    # Reglas 1 y 2: copiar con el botón; dos veces deja un solo documento
    boton = '[data-accion="copiar-para-hoy"][data-elemento="pa"]'
    await nav.evaluar(f'document.querySelector({json.dumps(boton)}).focus()')  # pulsar() hace clic sin dar el foco
    await nav.pulsar(boton, 800)
    boton_activo = await nav.evaluar('[document.activeElement.getAttribute("aria-disabled"), document.activeElement.textContent.trim()]')
    await abrir_subpestana_hoy(nav, 'ahora')
    comprobar('Copiar: pone la tarea en «Para hoy» con su documento {id, tipo, refId, dia}',
              await docs() == [{'id': 'tarea-pa', 'tipo': 'tarea', 'refId': 'pa', 'dia': hoy}] and await cuantas() == 1
              and 'pa' in await texto_de(nav, LISTA))
    comprobar('Copiar: en «Próximas tareas» pasa a «En Para hoy», con aria-disabled, sin perder el foco',
              boton_activo == ['true', 'En Para hoy'], str(boton_activo))
    await nav.evaluar('leerTareasYPasos().then(l => copiarAParaHoy(l.find(e => e.id === "pa")))')
    await nav.esperar(500)
    comprobar('Copiar dos veces: sigue habiendo un solo documento y una sola fila', len(await docs()) == 1 and await cuantas() == 1)
    # Repetida hecha hoy: la fila lleva la copia hecha (o, si no la hubiera, la propia) y nunca queda sin elemento
    filas_repetida = await nav.evaluar(f'''calcularParaHoy([{{ id: "r", titulo: "Rep", hecha: false }},
        {{ id: "r-1", serieId: "r", titulo: "Rep hecha", hecha: true, fechaHecha: "{hoy}" }}],
        [{{ id: "tarea-r", tipo: "tarea", refId: "r", dia: "{hoy}" }}], "{hoy}").map(f => [f.hecha, f.elemento && f.elemento.titulo])''')
    comprobar('Para hoy: una repetida hecha hoy enseña la copia hecha y no falla', filas_repetida == [[True, 'Rep hecha']], str(filas_repetida))

    # Regla 6: la repetida se copia la vez que toca y se da por hecha hoy
    await elegir_para_hoy(nav, 'pr')
    await elegir_para_hoy(nav, 'pv')
    comprobar('Copiar la repetida y la vencida: tres filas, las de días anteriores delante', await cuantas() == 3)
    estado_pr = await nav.evaluar('store.get("tasks", "pr")')

    # Regla 3: marcada, sigue visible y marcada (también la repetida, que pasa a su siguiente fecha)
    await nav.evaluar('document.querySelector("[data-lista=para-hoy] [data-tarea-id=pa]").click()')
    await nav.esperar(700)
    await nav.evaluar('document.querySelector("[data-lista=para-hoy] [data-tarea-id=pr]").click()')
    await nav.esperar(700)
    marcadas = await nav.evaluar('[...document.querySelectorAll("[data-lista=para-hoy] .fila-tarea")].map(f => [f.textContent.includes("Hecha"), f.querySelector("input").checked])')
    comprobar('Marcarlas desde «Para hoy»: siguen visibles, marcadas y con «Hecha» (la repetida también)',
              await cuantas() == 3 and sum(1 for hecha, marcada in marcadas if hecha and marcada) == 2, str(marcadas))
    comprobar('La repetida marcada pasa a su siguiente fecha y estaHechaEnFecha la da por hecha hoy',
              (await nav.evaluar('store.get("tasks", "pr")'))['fecha'] == pasado and estado_pr['fecha'] == hoy
              and await nav.evaluar(f'leerTareasYPasos().then(l => estaHechaEnFecha("pr", l, "{hoy}"))') is True)
    comprobar('Las hechas van detrás de las pendientes', await nav.evaluar('[...document.querySelectorAll("[data-lista=para-hoy] .fila-tarea")].map(f => f.querySelector("input").checked).join()') == 'false,true,true')

    # Regla 4: a medianoche lo hecho desaparece y lo pendiente sale «de ayer» con «Quitar»; lo hecho se limpia al cargar
    await ir_a_hoy(manana)
    textos = await nav.evaluar(f'[...document.querySelectorAll({json.dumps(filas)})].map(f => f.textContent.replace(/\\s+/g, " ").trim())')
    comprobar('Al día siguiente: lo hecho ayer desaparece y la vencida sale «de ayer»', len(textos) == 1 and 'pv' in textos[0] and 'de ayer' in textos[0], str(textos))
    comprobar('Al día siguiente: se limpian de paraHoy lo hecho en días anteriores', sorted(d['id'] for d in await docs()) == ['tarea-pv'], str(await docs()))
    await abrir_subpestana_hoy(nav, 'proximas')
    comprobar('Al día siguiente: la repetida ya no cuenta como elegida (vuelve a «Próximas tareas» con «Para hoy»)',
              await nav.evaluar('!!document.querySelector("[data-accion=copiar-para-hoy][data-elemento=pr]")'))
    await elegir_para_hoy(nav, 'pb')
    await ir_a_hoy(dia_mas(hoy, 5))
    textos = await nav.evaluar(f'[...document.querySelectorAll({json.dumps(filas)})].map(f => f.textContent.replace(/\\s+/g, " ").trim())')
    comprobar('Más de un día después: sale «del 5 nov» y no «de ayer»', len(textos) == 2 and any('pb' in t and 'del 5 nov' in t for t in textos)
              and any('pv' in t and 'del 4 nov' in t for t in textos), str(textos))
    await nav.evaluar('document.querySelector("[data-lista=para-hoy] [data-accion=quitar-para-hoy][data-documento=tarea-pv]").focus()')
    await nav.pulsar('[data-lista=para-hoy] [data-accion=quitar-para-hoy][data-documento="tarea-pv"]', 800)
    foco_en_la_lista = await nav.evaluar('!!document.activeElement.closest("[data-lista=para-hoy]")')
    # Margen de medio píxel: el navegador a veces mide 43,99997 px en una caja de 44 px (redondeo, no un fallo)
    cuenta_pequenos = f'[...document.querySelectorAll("[data-accion=quitar-para-hoy], [data-accion=copiar-para-hoy]")].filter(b => b.getBoundingClientRect().height < {TOQUE_MINIMO_PX} - 0.5).length'
    altos = await nav.evaluar(cuenta_pequenos)
    quitada = [d['id'] for d in await docs()] == ['tarea-pb'] and await cuantas() == 1 and await nav.evaluar('store.get("tasks", "pv")') is not None
    await abrir_subpestana_hoy(nav, 'proximas')
    altos += await nav.evaluar(cuenta_pequenos)
    comprobar('«Quitar»: la quita de «Para hoy» y la tarea sigue en su sitio, ya sin marca',
              quitada and await nav.evaluar('!!document.querySelector("[data-accion=copiar-para-hoy][data-elemento=pv]")'))
    comprobar('«Quitar»: el foco queda en la lista', foco_en_la_lista)
    comprobar(f'«Quitar» y «Para hoy» miden al menos {TOQUE_MINIMO_PX} px', altos == 0)
    await abrir_subpestana_hoy(nav, 'ahora')

    # Regla 7: borrada o descartada sale; si cambia de fecha, se queda
    await elegir_para_hoy(nav, 'pc')
    await nav.evaluar('store.get("tasks", "pc").then(t => store.set("tasks", t.id, { ...t, fecha: "2026-12-24" }))')
    await nav.esperar(700)
    comprobar('Si cambia de fecha, se queda en «Para hoy»', await cuantas() == 2 and 'pc' in await texto_de(nav, LISTA))
    await nav.evaluar('store.set("tasks", "pd", { id: "pd", titulo: "pd descartable", categoria: "otra", origen: "excel", fecha: "' + dia_mas(hoy, 6) + '", hecha: false })')
    await elegir_para_hoy(nav, 'pd')
    comprobar('Una del Excel elegida sale en «Para hoy»', 'pd descartable' in await texto_de(nav, LISTA))
    await nav.evaluar('descartarTarea("pd")')
    await nav.esperar(700)
    comprobar('Descartada: sale de «Para hoy»', 'pd descartable' not in await texto_de(nav, LISTA) and await cuantas() == 2)
    await nav.evaluar('borrarTareaPropia("pb")')
    await nav.esperar(700)
    comprobar('Borrada: sale de «Para hoy» y su documento desaparece', 'pb' not in await texto_de(nav, LISTA)
              and not any(d['refId'] == 'pb' for d in await docs()))

    # Copia de seguridad: la colección entra y una copia sin ella (anterior a la Etapa 5) también se restaura
    colecciones = await nav.evaluar('leerTodasLasColecciones()')
    comprobar('Copia de seguridad: lleva la colección paraHoy', isinstance(colecciones.get('paraHoy'), list) and len(colecciones['paraHoy']) >= 1)
    sin_ella = await nav.evaluar('(() => { try { validarCopia({ app: NOMBRE_APP, version: VERSION_COPIA, colecciones: { tasks: [] } }); return true; } catch (e) { return String(e); } })()')
    comprobar('Copia de seguridad: una copia sin paraHoy es válida y no cambia la versión de los datos',
              sin_ella is True and await nav.evaluar('VERSION_COPIA') == 3, str(sin_ella))

    await restaurar_colecciones(nav, copia)
    await nav.evaluar('simularHoy(null); document.querySelector("#notificacion").hidden = true')
    await nav.esperar(400)


# Qué bloque (por el id de su título) vive en cada subpestaña de Hoy; los demás no pueden estar en ella
BLOQUES_POR_SUBPESTANA_HOY = {
    'ahora': ['#titulo-foco', '#titulo-para-hoy'],
    'proximas': ['#titulo-proximos', '#titulo-bandeja'],
    'semana': ['#titulo-habitos', '#titulo-grafica', '#titulo-resumen-estudios'],
}
CLAVE_SUBPESTANA_HOY = 'panel-dispositivo:subpestana:hoy'


async def probar_subpestanas_hoy(nav):
    """Etapa 7c: Hoy se reparte en Ahora, Próximas y Semana; cada bloque está solo en la suya, #hoy abre la recordada
    (o Ahora), el aviso de la revisión semanal sale arriba en las tres y la barra se queda fija al bajar."""
    await nav.evaluar(f'localStorage.removeItem("{CLAVE_SUBPESTANA_HOY}"); location.hash = "#hoy"; 0')
    await nav.esperar(600)
    titulos = await nav.evaluar('[...document.querySelectorAll("#contenido [role=tab][data-subpestana]")].map(b => [b.dataset.subpestana, b.firstChild.textContent.trim()])')
    comprobar('Hoy: tres subpestañas, Ahora, Próximas y Semana', titulos == [['ahora', 'Ahora'], ['proximas', 'Próximas'], ['semana', 'Semana']], str(titulos))
    comprobar('Hoy: #hoy, sin nada recordado, abre «Ahora»', await nav.evaluar('document.querySelector("[role=tab][aria-selected=true]").dataset.subpestana') == 'ahora')

    for abierta, propios in BLOQUES_POR_SUBPESTANA_HOY.items():
        await abrir_subpestana_hoy(nav, abierta)
        ajenos = [bloque for otra, bloques in BLOQUES_POR_SUBPESTANA_HOY.items() if otra != abierta for bloque in bloques]
        presentes = await nav.evaluar(f'{json.dumps(propios)}.every(b => !!document.querySelector("#panel-subpestana " + b))')
        intrusos = await nav.evaluar(f'{json.dumps(ajenos)}.filter(b => !!document.querySelector(b))')
        comprobar(f'Hoy › {abierta}: sus bloques están y los de las otras subpestañas no', presentes and intrusos == [], str(intrusos))

    # El aviso de la revisión semanal (domingo) sale siempre arriba, antes de los bloques, en las tres
    domingo = await nav.evaluar('calcularSemana(obtenerHoy())[6]')
    await nav.evaluar(f'simularHoy("{domingo}")')
    for abierta in BLOQUES_POR_SUBPESTANA_HOY:
        await abrir_subpestana_hoy(nav, abierta, 600)
        arriba = await nav.evaluar('(() => { const aviso = document.querySelector("[data-accion=empezar-revision]"); const panel = document.querySelector("#panel-subpestana");'
                                   ' return !!aviso && panel.firstElementChild.contains(aviso) && !!panel.querySelector(".rejilla-hoy"); })()')
        comprobar(f'Hoy › {abierta}: el aviso de la revisión semanal sale arriba', arriba)
    await nav.evaluar('simularHoy(null); 0')

    # La subpestaña se recuerda por dispositivo: #hoy abre la última elegida
    await abrir_subpestana_hoy(nav, 'proximas')
    comprobar('Hoy: la subpestaña elegida se guarda en este dispositivo', await nav.evaluar(f'localStorage.getItem("{CLAVE_SUBPESTANA_HOY}")') == 'proximas')
    await nav.evaluar('location.hash = "#estudios"; 0')
    await nav.esperar(500)
    await nav.evaluar('location.hash = "#hoy"; 0')
    await nav.esperar(600)
    comprobar('Hoy: #hoy abre la subpestaña recordada (Próximas)', await nav.evaluar('document.querySelector("[role=tab][aria-selected=true]").dataset.subpestana') == 'proximas'
              and await nav.se_ve('#titulo-bandeja'))

    # La barra de pestañas queda fija arriba al bajar (el hueco del salto lo da scroll-margin-top de las tarjetas)
    fija = await nav.evaluar('(b => { const e = getComputedStyle(b); return [e.position, e.top]; })(document.querySelector(".subpestanas"))')
    comprobar('Hoy: la barra de subpestañas es fija (sticky) arriba', fija[0] == 'sticky' and fija[1] == '0px', str(fija))
    margen = await nav.evaluar('parseFloat(getComputedStyle(document.querySelector("#panel-subpestana .tarjeta")).scrollMarginTop)')
    comprobar('Hoy: el salto a un elemento deja sitio a la barra fija', margen >= await nav.evaluar('document.querySelector(".subpestanas").offsetHeight'), str(margen))
    await abrir_subpestana_hoy(nav, 'ahora')


# ---------------------------------------------------------------------------
# Etapa 7c · encargo 3: tablero semanal (Hoy › Semana)
# ---------------------------------------------------------------------------

DOMINGO_TABLERO = '2026-11-08'   # hoy en estas pruebas: la semana mostrada va del lunes 2 al domingo 8 de noviembre


async def probar_logica_tablero_semana(nav):
    """calcularTableroSemana (puro): los 7 días, dónde sale cada tarea, su estado y su orden."""
    hoy = DOMINGO_TABLERO
    elementos = [
        tarea('vieja', '2026-10-28', titulo='Vieja'),                                  # antes de la semana y sin hacer: primer día
        tarea('lunes', '2026-11-02'),                                                  # vencida en su día
        tarea('hecha-mi', '2026-11-03', True, fechaHecha='2026-11-04'),                # hecha otro día: sale el día en que se hizo
        tarea('sin-fecha'),                                                            # no sale
        tarea('hoy', hoy),
        tarea('hoy-a', hoy, titulo='Aaa'),
        tarea('siguiente', '2026-11-10'),                                              # semana que viene
        tarea('hecha-vieja', '2026-10-20', True, fechaHecha='2026-10-21'),             # hecha en otra semana
        tarea('hecha-sin-dia', '2026-11-05', True),                                    # hecha sin fechaHecha: sale en su fecha
    ]
    para_hoy = [{'documento': {'id': 'tarea-hoy', 'refId': 'hoy'}, 'elemento': elementos[4], 'hecha': False}]
    t = await nav.evaluar(f'calcularTableroSemana({json.dumps(elementos)}, {json.dumps(para_hoy)}, "{hoy}", 0)')
    fechas = [dia['fecha'] for dia in t['dias']]
    comprobar('Tablero: 7 días de lunes a domingo (domingo simulado = último)',
              fechas == [f'2026-11-0{n}' for n in range(2, 9)] and [d['esHoy'] for d in t['dias']] == [False] * 6 + [True], str(fechas))
    ids = lambda indice: [x['elemento']['id'] for x in t['dias'][indice]['tareas']]
    comprobar('Tablero: la pendiente anterior a la semana va al primer día, delante de la de su fecha', ids(0) == ['vieja', 'lunes'], str(ids(0)))
    comprobar('Tablero: una hecha sale el día en que se hizo (no el de su fecha)', ids(2) == ['hecha-mi'] and ids(1) == [], f'{ids(1)} {ids(2)}')
    comprobar('Tablero: una hecha sin fechaHecha no desaparece: sale en su fecha', ids(3) == ['hecha-sin-dia'], str(ids(3)))
    comprobar('Tablero: los estados son vencida, hecha y pendiente',
              [x['estado'] for x in t['dias'][0]['tareas']] == ['vencida', 'vencida'] and t['dias'][2]['tareas'][0]['estado'] == 'hecha'
              and t['dias'][6]['tareas'][0]['estado'] == 'pendiente')
    comprobar('Tablero: dentro del día, por título; sin fecha y de otras semanas no salen', ids(6) == ['hoy-a', 'hoy'] and 'sin-fecha' not in sum((ids(i) for i in range(7)), []), str(ids(6)))
    comprobar('Tablero: marca cuál está en «Para hoy» (con su documento)', t['dias'][6]['tareas'][1]['documentoParaHoyId'] == 'tarea-hoy' and t['dias'][6]['tareas'][0]['documentoParaHoyId'] is None)
    siguiente = await nav.evaluar(f'calcularTableroSemana({json.dumps(elementos)}, [], "{hoy}", 1)')
    comprobar('Tablero: la semana siguiente (9–15 nov) lleva su tarea y las vencidas de antes en el primer día',
              siguiente['semana'][0] == '2026-11-09' and [x['elemento']['id'] for x in siguiente['dias'][1]['tareas']] == ['siguiente']
              and [x['elemento']['id'] for x in siguiente['dias'][0]['tareas']] == ['vieja', 'lunes'] and 'hecha-mi' not in str(siguiente['dias']))
    pasada = await nav.evaluar(f'calcularTableroSemana({json.dumps(elementos)}, [], "{hoy}", -2)')   # 19–25 oct
    comprobar('Tablero: en una semana ya pasada no se amontonan vencidas y sí sale lo hecho ese día',
              [x['elemento']['id'] for x in sum((d['tareas'] for d in pasada['dias']), [])] == ['hecha-vieja'], str(pasada['semana']))
    por_confirmar = tarea('pc', '2026-11-03', origen='excel', tipo='entrega')
    estado = await nav.evaluar(f'calcularTableroSemana([{json.dumps(por_confirmar)}], [], "{hoy}", 0).dias[1].tareas[0].estado')
    comprobar('Tablero: una entrega del Excel con la fecha pasada sale «por confirmar», no vencida', estado == 'por-confirmar', str(estado))


async def probar_tablero_semanal(nav):
    """Hoy › Semana en el navegador: columnas, flechas, estados, acciones, cajón, responsive y móvil."""
    hoy = DOMINGO_TABLERO
    copia = await guardar_colecciones(nav)
    await nav.evaluar('Promise.all(["tasks", "foco", "paraHoy"].map(c => store.list(c).then(l => Promise.all(l.map(d => store.remove(c, d.id))))))')
    for datos in (tarea('tb_vieja', '2026-10-28'), tarea('tb_lun', '2026-11-02'), tarea('tb_hecha', '2026-11-04', True, fechaHecha='2026-11-04'),
                  tarea('tb_hoy', hoy), tarea('tb_sig', '2026-11-10'),
                  tarea('tb_larga', '2026-11-03', titulo='Desbloquear_el_Rutas_con_un_titulo_larguisimo_sin_espacios', etiqueta='Proyectos · Blog de viajes y escapadas')):
        await nav.evaluar(f'store.set("tasks", "{datos["id"]}", {json.dumps({**datos, "origen": "mia"})})')
    await nav.evaluar(f'simularHoy("{hoy}"); localStorage.setItem("panel-dispositivo:subpestana:hoy", "ahora"); location.hash = "#hoy/ahora"; 0')
    await nav.esperar(800)
    comprobar('Tablero: en Hoy › Ahora el cajón está abierto', not await nav.evaluar('document.querySelector("#cajon").hidden'))
    await nav.evaluar('location.hash = "#hoy/semana"; 0')
    await nav.esperar(800)
    en_columna = lambda dia, extra='': f'#panel-subpestana .dia-tablero:nth-child({dia}) {extra}'.strip()
    texto_dia = lambda dia: texto_de(nav, f'#panel-subpestana .dia-tablero:nth-child({dia})')

    # Columnas de lunes a domingo, hoy resaltado y rango
    cabeceras = await nav.evaluar('[...document.querySelectorAll(".dia-tablero-cabecera")].map(h => h.querySelector(".dia-tablero-nombre").textContent + h.querySelector(".dia-tablero-numero").textContent)')
    comprobar('Tablero: siete columnas, de Lun 2 a Dom 8', cabeceras == ['Lun2', 'Mar3', 'Mié4', 'Jue5', 'Vie6', 'Sáb7', 'Dom8'], str(cabeceras))
    comprobar('Tablero: hoy (domingo) resaltado y con aria-current',
              await nav.evaluar('[...document.querySelectorAll(".dia-tablero")].map(d => d.classList.contains("es-hoy")).join()') == 'false,false,false,false,false,false,true'
              and await nav.evaluar('!!document.querySelector(".dia-tablero.es-hoy [aria-current=date]")'))
    comprobar('Tablero: el rango de fechas', '2 nov – 8 nov 2026' in await texto_de(nav, '.rango-tablero'), await texto_de(nav, '.rango-tablero'))
    comprobar('Tablero: está arriba, antes de Hábitos',
              await nav.evaluar('document.querySelector("#titulo-tablero").compareDocumentPosition(document.querySelector("#titulo-habitos")) & Node.DOCUMENT_POSITION_FOLLOWING') > 0)
    # Los pasos de proyecto del ejemplo caen en fechas de esta semana: la columna vacía se mira un año más adelante
    await nav.evaluar('estadoHoy.desplazamientoSemanas = 52; programarRepintado(); 0')
    await nav.esperar(600)
    vacias = await nav.evaluar('[...document.querySelectorAll(".dia-tablero")].map(d => d.querySelector(":scope > .apagado")?.textContent)')
    # El primer día de una semana futura lleva las vencidas de antes (regla documentada); los otros seis, nada
    comprobar('Tablero: una columna sin tareas dice «Nada con fecha»', vacias[1:] == ['Nada con fecha'] * 6, str(vacias))
    await nav.evaluar('estadoHoy.desplazamientoSemanas = 0; programarRepintado(); 0')
    await nav.esperar(600)

    # Estados: vencida en rojo con ⚠ y «Vencida»; hecha en verde, tachada y con ✓
    comprobar('Tablero: la vencida anterior a la semana sale en el primer día, con .fecha-vencida, ⚠ y «Vencida»',
              await nav.evaluar('(c => !!c && !!c.querySelector("svg") && c.textContent.includes("Vencida"))(document.querySelector(".dia-tablero:nth-child(1) .fecha-vencida"))')
              and 'tb_vieja' in await texto_dia(1) and 'tb_lun' in await texto_dia(1))
    hecha = await nav.evaluar('''(() => { const fila = document.querySelector(".dia-tablero:nth-child(3) .fila-hecha");
        const sonda = document.createElement("i"); sonda.style.backgroundColor = "var(--verde-suave)"; document.body.append(sonda);
        const fondo = getComputedStyle(sonda).backgroundColor; sonda.remove();
        return { fila: !!fila, verde: getComputedStyle(fila).backgroundColor === fondo,
          tachada: getComputedStyle(fila.querySelector(".fila-tarea-titulo")).textDecorationLine === "line-through",
          marca: !!fila.querySelector(".fecha-hecha svg"), casilla: fila.querySelector("input").checked }; })()''')
    comprobar('Tablero: una hecha sale verde, tachada y con ✓ el día en que se hizo', all(hecha.values()), str(hecha))
    comprobar('Tablero: las tareas de otra semana no salen', 'tb_sig' not in await texto_de(nav, '.tablero-semana'))
    comprobar('Tablero: las hechas y las vencidas no llevan «Para hoy» si están hechas; las pendientes sí',
              not await nav.evaluar('!!document.querySelector(".fila-hecha [data-accion]")') and await nav.evaluar('document.querySelectorAll(".tablero-semana [data-accion=copiar-para-hoy]").length') == 4)

    # El cajón se cierra solo en Semana, sin guardarlo, y vuelve a abrirse en Ahora
    comprobar('Tablero: en Hoy › Semana el cajón se cierra solo', await nav.evaluar('document.querySelector("#cajon").hidden'))
    columnas = lambda: nav.evaluar('getComputedStyle(document.querySelector(".tablero-semana")).gridTemplateColumns.split(" ").length')
    ancho = await nav.evaluar('document.querySelector(".contenedor-tablero").clientWidth')
    comprobar('Tablero: 7 columnas solo si el contenedor da 150 px a cada una (≥ 1100 px); con menos, cuadrícula de al menos 220 px',
              (await columnas() == 7) == (ancho >= 1100) and (ancho >= 1100 or ancho / await columnas() >= 220), f'{ancho} px, {await columnas()} columnas')
    # Nada se sale de su tarjeta y la etiqueta no es un círculo (alto < 3 líneas), con el cajón cerrado a 1280 px y a 1600 px
    medir = '''(() => { const unaLinea = parseFloat(getComputedStyle(document.querySelector(".dia-tablero .chip")).lineHeight) || 16;
        const filas = [...document.querySelectorAll(".dia-tablero .fila-tarea")];
        const larga = [...document.querySelectorAll(".dia-tablero .chip")].find(c => c.textContent.includes("Blog de viajes y escapadas"));
        return { desbordan: filas.filter(f => f.scrollWidth > f.clientWidth + 1 || [...f.querySelectorAll("*")].some(e => e.getBoundingClientRect().right > f.getBoundingClientRect().right + 1)).length,
          dias: [...document.querySelectorAll(".dia-tablero")].filter(d => d.scrollWidth > d.clientWidth + 1).length,
          alto: larga.getBoundingClientRect().height, unaLinea, radio: getComputedStyle(larga).borderTopLeftRadius, columnas: getComputedStyle(document.querySelector(".tablero-semana")).gridTemplateColumns.split(" ").length }; })()'''
    medidas = await nav.evaluar(medir)
    comprobar('Tablero 1280: ninguna tarjeta ni día se desborda y la etiqueta larga no es una píldora circular',
              medidas['desbordan'] == 0 and medidas['dias'] == 0 and medidas['alto'] < 3 * medidas['unaLinea'] and medidas['radio'] != '999px', str(medidas))
    await nav.enviar('Emulation.setDeviceMetricsOverride', width=1600, height=900, deviceScaleFactor=1, mobile=False)
    await nav.esperar(500)
    ancho_grande = await nav.evaluar(medir)
    comprobar('Tablero 1600: siete columnas, sin desbordes y con la etiqueta en caja', ancho_grande['columnas'] == 7 and ancho_grande['desbordan'] == 0 and ancho_grande['dias'] == 0 and ancho_grande['radio'] != '999px', str(ancho_grande))
    await nav.enviar('Emulation.clearDeviceMetricsOverride')
    await nav.esperar(300)
    for estrecho, esperadas in ((600, 2), (300, 1)):
        await nav.evaluar(f'document.querySelector(".contenedor-tablero").style.width = "{estrecho}px"')
        comprobar(f'Tablero: con {estrecho} px de contenedor, {esperadas} columna(s) de al menos 220 px', await columnas() == esperadas, str(await columnas()))
    await nav.evaluar('document.querySelector(".contenedor-tablero").style.width = ""; 0')
    await nav.pulsar('#pestana-cajon', 300)
    await nav.evaluar('store.set("tasks", "tb_otra", {"id":"tb_otra","titulo":"tb_otra","hecha":false,"categoria":"otra","origen":"mia","fecha":"2026-11-05"})')
    await nav.esperar(700)
    comprobar('Tablero: si lo abres tú, un repintado no lo vuelve a cerrar', not await nav.evaluar('document.querySelector("#cajon").hidden'))
    await nav.evaluar('location.hash = "#hoy/proximas"; 0')
    await nav.esperar(700)
    comprobar('Tablero: al salir de Semana el cajón vuelve a su estado en Hoy (abierto)', not await nav.evaluar('document.querySelector("#cajon").hidden'))
    await nav.evaluar('location.hash = "#hoy/semana"; 0')
    await nav.esperar(700)
    comprobar('Tablero: al volver a Semana se cierra otra vez', await nav.evaluar('document.querySelector("#cajon").hidden'))
    await nav.evaluar('store.remove("tasks", "tb_otra"); 0')
    await nav.esperar(500)

    # «Para hoy» y «Quitar de hoy»
    boton = '.tablero-semana [data-accion=copiar-para-hoy][data-elemento=tb_lun]'
    await nav.evaluar(f'document.querySelector({json.dumps(boton)}).focus()')
    await nav.pulsar(boton, 800)
    comprobar('Tablero: «Para hoy» crea el documento de Para hoy', [d['id'] for d in await nav.evaluar('store.list("paraHoy")')] == ['tarea-tb_lun'])
    quitar = '.tablero-semana [data-accion=quitar-para-hoy]'
    comprobar('Tablero: la tarea pasa a «Quitar de hoy» y el foco se queda en ese botón',
              await nav.evaluar(f'document.querySelector({json.dumps(quitar)})?.textContent.trim()') == 'Quitar de hoy'
              and await nav.evaluar('document.activeElement.dataset.claveFoco') == 'tablero-para-hoy-tb_lun')
    await nav.pulsar(quitar, 800)
    comprobar('Tablero: «Quitar de hoy» borra el documento y vuelve «Para hoy»',
              await nav.evaluar('store.list("paraHoy")') == [] and await nav.evaluar(f'!!document.querySelector({json.dumps(boton)})'))

    # Marcar hecha desde el tablero: la misma casilla del cajón y de las listas
    await nav.pulsar('.tablero-semana input[data-tarea-id=tb_hoy]', 800)
    guardada = await nav.evaluar('store.get("tasks", "tb_hoy")')
    comprobar('Tablero: la casilla deja la tarea hecha en los datos (hoy, a tiempo)', guardada['hecha'] and guardada['fechaHecha'] == hoy and guardada['aTiempo'], str(guardada))
    comprobar('Tablero: tras marcarla sale hecha (verde y tachada) en la columna de hoy',
              await nav.evaluar('!!document.querySelector(".dia-tablero.es-hoy .fila-hecha")'))

    # Flechas: el rango y el contenido cambian, y la semana no se guarda
    claves = await nav.evaluar('JSON.stringify([Object.keys(localStorage), ' + 'location.hash])')
    await nav.pulsar('[data-accion=cambiar-semana][data-pasos="1"]', 800)
    comprobar('Tablero: «Semana siguiente» muestra 9 – 15 nov y su tarea del martes 10',
              '9 nov – 15 nov 2026' in await texto_de(nav, '.rango-tablero') and 'tb_sig' in await texto_dia(2) and 'tb_hoy' not in await texto_de(nav, '.tablero-semana'))
    comprobar('Tablero: en la semana siguiente nadie está resaltado como hoy y el foco sigue en la flecha',
              not await nav.evaluar('!!document.querySelector(".dia-tablero.es-hoy")') and await nav.evaluar('document.activeElement.dataset.claveFoco') == 'semana-siguiente')
    comprobar('Tablero: la semana mostrada no se guarda (ni en localStorage ni en la ruta)', await nav.evaluar('JSON.stringify([Object.keys(localStorage), location.hash])') == claves)
    await nav.pulsar('[data-accion=cambiar-semana][data-pasos="-1"]', 600)
    await nav.pulsar('[data-accion=cambiar-semana][data-pasos="-1"]', 800)
    comprobar('Tablero: «Semana anterior» dos veces muestra 26 oct – 1 nov y lo hecho ese día no está',
              '26 oct – 1 nov 2026' in await texto_de(nav, '.rango-tablero') and 'tb_hecha' not in await texto_de(nav, '.tablero-semana'))
    await nav.pulsar('[data-accion=cambiar-semana][data-pasos="1"]', 800)
    comprobar('Tablero: volver a la actual deja lo de antes', '2 nov – 8 nov 2026' in await texto_de(nav, '.rango-tablero') and 'tb_hecha' in await texto_dia(3))

    # Atajo ← / →: cambian de semana con el foco en el tablero; no con el foco en un campo ni en una subpestaña
    rango = lambda: texto_de(nav, '.rango-tablero')
    await nav.evaluar('document.querySelector("[data-accion=cambiar-semana][data-pasos=\\"1\\"]").focus()')
    await pulsar_tecla(nav, 'ArrowRight', 39)
    comprobar('Tablero: → con el foco en el tablero pasa a la semana siguiente y el foco queda en su flecha',
              '9 nov – 15 nov 2026' in await rango() and await nav.evaluar('document.activeElement.dataset.claveFoco') == 'semana-siguiente', await rango())
    await pulsar_tecla(nav, 'ArrowLeft', 37)
    comprobar('Tablero: ← vuelve a la semana anterior', '2 nov – 8 nov 2026' in await rango(), await rango())
    await nav.evaluar('document.querySelector(".tablero-semana input[data-tarea-id=tb_lun]:not(:disabled)").focus()')
    await nav.esperar(300)
    comprobar('Tablero: (previo) el foco está en la casilla del tablero',
              await nav.evaluar('document.activeElement.matches(".tablero-semana input[type=checkbox]")'))
    await pulsar_tecla(nav, 'ArrowRight', 39)
    comprobar('Tablero: → con el foco en una casilla sí pasa a la semana siguiente', '9 nov – 15 nov 2026' in await rango(), await rango())
    await pulsar_tecla(nav, 'ArrowLeft', 37)
    comprobar('Tablero: ← con el foco en una casilla (o en la flecha) vuelve a la actual', '2 nov – 8 nov 2026' in await rango(), await rango())
    # Un campo de texto dentro del tablero (se inserta uno temporal) conserva sus flechas
    await nav.evaluar('(() => { const campo = document.createElement("input"); campo.type = "text"; campo.id = "campo-prueba-flechas"; document.querySelector(".tarjeta-tablero").append(campo); campo.focus(); })()')
    await nav.esperar(300)
    await pulsar_tecla(nav, 'ArrowRight', 39)
    comprobar('Tablero: → con el foco en un campo de texto no cambia la semana', '2 nov – 8 nov 2026' in await rango(), await rango())
    await nav.evaluar('document.querySelector("#campo-prueba-flechas").remove(); 0')
    await nav.evaluar('document.querySelector("[role=tab][data-subpestana=semana]").focus()')
    await nav.esperar(300)
    await pulsar_tecla(nav, 'ArrowRight', 39)
    # La subpestaña sí mueve a la de al lado (su propio atajo), pero la semana mostrada no cambia
    comprobar('Tablero: → con el foco en una subpestaña no cambia la semana', await nav.evaluar('estadoHoy.desplazamientoSemanas') == 0)
    await nav.evaluar('location.hash = "#hoy/semana"; 0')
    await nav.esperar(600)

    # Móvil: una columna, sin scroll horizontal, 44 px y el día de hoy a la vista al entrar
    await nav.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
    await nav.evaluar('location.hash = "#hoy/semana"; location.reload()')
    await nav.esperar(1500)
    await nav.evaluar('location.hash = "#hoy/proximas"; 0')
    await nav.esperar(600)
    await nav.evaluar('location.hash = "#hoy/semana"; 0')
    await nav.esperar(900)
    comprobar('Tablero móvil: una columna y sin scroll horizontal',
              await columnas() == 1 and await nav.evaluar('document.documentElement.scrollWidth') <= ANCHO_MOVIL, f'{await columnas()} columnas')
    pequenos = await nav.evaluar(f'[...document.querySelectorAll(".tablero-semana button, .tablero-semana .casilla, [data-accion=cambiar-semana]")].filter(e => e.getBoundingClientRect().height < {TOQUE_MINIMO_PX} - 0.5).map(e => e.className || e.tagName)')
    comprobar(f'Tablero móvil: botones, casillas y flechas de al menos {TOQUE_MINIMO_PX} px', pequenos == [], str(pequenos[:5]))
    posicion = await nav.evaluar('document.querySelector(".dia-tablero.es-hoy").getBoundingClientRect().top')
    comprobar('Tablero móvil: al abrir Semana, el día de hoy queda a la vista', 0 <= posicion < ALTO_MOVIL, str(posicion))
    await nav.enviar('Emulation.clearDeviceMetricsOverride')
    await nav.evaluar('simularHoy(null); location.hash = "#hoy/ahora"; 0')
    await restaurar_colecciones(nav, copia)


async def probar_avisos_de_subpestanas_hoy(nav):
    """Contadores de Hoy con un día simulado: «Ahora» cuenta las por confirmar y «Próximas» las vencidas (las por confirmar no)."""
    hoy = '2026-11-04'
    por_confirmar = tarea('pc', '2026-11-01', origen='excel', tipo='entrega')
    vencidas = [tarea('v1', '2026-11-02'), tarea('v2', '2026-11-03'), tarea('hecha', '2026-11-02', True), tarea('futura', '2026-11-09')]
    datos = json.dumps({'tasks': [por_confirmar, *vencidas], 'pasos': [], 'proyectos': []})
    cuentas = await nav.evaluar(f'contarAvisosDeSubpestanas("hoy", {datos}, "{hoy}")')
    comprobar('Avisos de Hoy: Ahora = 1 por confirmar, Próximas = 2 vencidas, Semana sin contador',
              cuentas == {'ahora': 1, 'proximas': 2, 'semana': 0}, str(cuentas))
