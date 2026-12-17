"""Pruebas de la sección Hogar (Etapa 7b). Solo usan las ayudas comunes (pruebas/ayudas.py), nunca las
de otra sección. Se lanzan desde pruebas/prueba_navegador.py, en su orden."""
from ayudas import *  # comprobar, Navegador, constantes y ayudas comunes


async def abrir_subpestana_hogar(nav, subpestana, espera=500):
    """Hogar se reparte en subpestañas (tareas, menu, platos, balance): antes de mirar un bloque se abre la suya."""
    await nav.evaluar(f'location.hash = "#hogar/{subpestana}"; 0')
    await nav.esperar(espera)


async def probar_logica_hogar(nav):
    # Semanas lejanas (2030) para no chocar con los datos de ejemplo; el 7 de enero de 2030 es lunes
    semana1 = await nav.evaluar('calcularSemana("2030-01-07")')
    semana2 = await nav.evaluar('calcularSemana("2030-01-14")')
    s1, s2 = json.dumps(semana1), json.dumps(semana2)
    comprobar('Menú: la semana de prueba va de lunes a domingo', semana1[0] == '2030-01-07' and semana1[6] == '2030-01-13')

    await nav.evaluar('guardarHuecoMenu("2030-01-07", "comida", { platoId: "pl01" })')
    comprobar('Menú: guardar un hueco crea el documento del día', await nav.evaluar('store.get("menu", "2030-01-07").then(d => d.comida.platoId)') == 'pl01')
    await nav.evaluar('guardarHuecoMenu("2030-01-07", "comida", null)')
    comprobar('Menú: un día sin nada planeado no se guarda', await nav.evaluar('store.get("menu", "2030-01-07")') is None)

    comprobar('Otro plato: si coincide con uno de mis platos, se usa ese',
              await nav.evaluar('store.list("platos").then(l => crearHuecoDesdeTexto("  lentejas ", l))') == {'platoId': 'pl01'})
    comprobar('Otro plato: si no existe, queda como nuevo por decidir',
              await nav.evaluar('store.list("platos").then(l => crearHuecoDesdeTexto("Paella", l))') == {'texto': 'Paella', 'nuevo': True})

    comprobar('Aviso de plato nuevo: el sábado aún no', await nav.evaluar(f'tocaDecidirPlatosNuevos({s1}, "2030-01-12")') is False)
    comprobar('Aviso de plato nuevo: desde el domingo de esa semana', await nav.evaluar(f'tocaDecidirPlatosNuevos({s1}, "2030-01-13")') is True)
    comprobar('Aviso de plato nuevo: sigue en las semanas pasadas', await nav.evaluar(f'tocaDecidirPlatosNuevos({s1}, "2030-01-20")') is True)

    await nav.evaluar('guardarHuecoMenu("2030-01-07", "cena", { texto: "Paella", nuevo: true })')
    await nav.evaluar('guardarHuecoMenu("2030-01-09", "comida", { texto: "paella ", nuevo: true })')
    await nav.evaluar('guardarHuecoMenu("2030-01-08", "cena", { texto: "Fabada", nuevo: true })')
    nuevos = await nav.evaluar(f'store.list("menu").then(l => platosNuevosPorDecidir(l, {s1}))')
    comprobar('Platos nuevos: sin repetir nombres', nuevos == ['Paella', 'Fabada'], str(nuevos))
    await nav.evaluar(f'decidirPlatoNuevo("Paella", {s1}, "anadir")')
    paella = await nav.evaluar('store.list("platos").then(l => l.find(p => p.nombre === "Paella"))')
    comprobar('«Añadir a mis platos»: crea el plato y los huecos apuntan a él',
              paella is not None
              and await nav.evaluar('store.get("menu", "2030-01-07").then(d => d.cena.platoId)') == paella['id']
              and await nav.evaluar('store.get("menu", "2030-01-09").then(d => d.comida.platoId)') == paella['id'])
    await nav.evaluar(f'decidirPlatoNuevo("Fabada", {s1}, "descartar")')
    comprobar('«Descartar»: el texto se queda y ya no pregunta',
              await nav.evaluar('store.get("menu", "2030-01-08").then(d => d.cena)') == {'texto': 'Fabada', 'nuevo': False}
              and await nav.evaluar(f'store.list("menu").then(l => platosNuevosPorDecidir(l, {s1}).length)') == 0)

    # Copiar la semana pasada: solo huecos vacíos; los nuevos copiados no vuelven a preguntar
    await nav.evaluar('guardarHuecoMenu("2030-01-10", "comida", { texto: "Migas", nuevo: true })')
    await nav.evaluar('guardarHuecoMenu("2030-01-14", "cena", { platoId: "pl02" })')  # el lunes de la semana 2 ya está ocupado
    rellenados = await nav.evaluar(f'copiarSemanaPasada({s2})')
    comprobar('Copiar la semana pasada: no pisa lo que ya hay', await nav.evaluar('store.get("menu", "2030-01-14").then(d => d.cena.platoId)') == 'pl02')
    comprobar('Copiar la semana pasada: rellena los vacíos', rellenados == 3 and await nav.evaluar('store.get("menu", "2030-01-15").then(d => d.cena.texto)') == 'Fabada', str(rellenados))
    comprobar('Copiar la semana pasada: un plato nuevo copiado no sale como nuevo',
              await nav.evaluar('store.get("menu", "2030-01-17").then(d => d.comida)') == {'texto': 'Migas', 'nuevo': False})
    comprobar('Semana siguiente: cuenta los platos apuntados', await nav.evaluar(f'store.list("menu").then(l => contarPlatosApuntados(l, {s2}))') == 4)
    await nav.evaluar(f'limpiarSemana({s2})')
    await nav.evaluar(f'limpiarSemana({s1})')
    comprobar('Limpiar la semana: no queda nada', await nav.evaluar(f'store.list("menu").then(l => contarPlatosApuntados(l, {s2}) + contarPlatosApuntados(l, {s1}))') == 0)

    # Platos e ingredientes
    comprobar('Ingredientes separados por comas, sin vacíos ni repetidos', await nav.evaluar('separarPorComas("Tomate, pepino ,TOMATE,, ajo")') == ['Tomate', 'pepino', 'ajo'])
    error = await nav.evaluar('crearPlato("lentejas").then(() => "", e => e.message)')
    comprobar('No se puede crear un plato repetido', 'Ya tienes' in error, error)
    comprobar('Añadir un ingrediente repetido no lo duplica', await nav.evaluar('anadirIngredienteAPlato("pl01", "chorizo")') is False)
    await nav.evaluar('anadirIngredienteAPlato("pl01", "Pimentón")')
    await nav.evaluar('quitarIngredienteDePlato("pl01", "pimentón")')
    comprobar('Añadir y quitar un ingrediente del plato', 'Pimentón' not in await nav.evaluar('store.get("platos", "pl01").then(p => p.ingredientes)'))
    await nav.evaluar(f'cambiarPlatoRetirado("{paella["id"]}", true)')
    retirado = await nav.evaluar(f'store.get("platos", "{paella["id"]}")')
    comprobar('Retirar un plato lo marca, no lo borra', retirado is not None and retirado['retirado'])
    recuperado = await nav.evaluar('crearPlato("Paella", ["Arroz"])')
    comprobar('Crear un plato que estaba retirado lo recupera (sin duplicar)', recuperado['id'] == paella['id'] and not recuperado['retirado'] and 'Arroz' in recuperado['ingredientes'])

    # Compra
    comprobar('«En la lista» no distingue mayúsculas', await nav.evaluar('estaEnLaCompra("CHORIZO", [{ texto: "chorizo" }])') is True)
    comprobar('Texto para Keep: un artículo por línea', await nav.evaluar('textoDeLaCompra([{ texto: "Pan" }, { texto: "Leche" }])') == 'Pan\nLeche')

    # Editar y borrar tareas
    tarea = await nav.evaluar('crearTarea({ titulo: "Probar edición", categoria: "hogar" })')
    editada = await nav.evaluar(f'editarTarea("{tarea["id"]}", {{ titulo: " Editada ", fecha: null, repetir: {{ cada: 2, unidad: "semanas" }} }})')
    comprobar('Editar tarea: repetida sin fecha empieza hoy',
              editada['titulo'] == 'Editada' and editada['fecha'] == await nav.evaluar('obtenerHoy()') and editada['repetir'] == {'cada': 2, 'unidad': 'semanas'})
    error = await nav.evaluar(f'editarTarea("{tarea["id"]}", {{ titulo: "", fecha: null, repetir: null }}).then(() => "", e => e.errores[0].campo)')
    comprobar('Editar tarea: valida igual que al crear', error == 'titulo')
    await nav.evaluar(f'borrarTarea("{tarea["id"]}")')
    comprobar('Borrar tarea', await nav.evaluar(f'store.get("tasks", "{tarea["id"]}")') is None)


async def probar_tareas_hogar(nav):
    await abrir_subpestana_hogar(nav, 'tareas')
    hoy = await nav.evaluar('obtenerHoy()')
    esperadas = await nav.evaluar('store.list("tasks").then(l => ordenarPendientes(l).filter(t => t.categoria === "hogar").length)')
    comprobar('Hogar: lista solo las tareas de Hogar pendientes', await nav.evaluar('document.querySelectorAll("[data-lista=hogar] .fila-tarea").length') == esperadas)
    comprobar('Hogar: «No se repite» por defecto', await nav.evaluar('document.querySelector("#form-tarea-hogar").elements.repetir.value') == 'no')
    await nav.evaluar('document.querySelector("#form-tarea-hogar").requestSubmit()')
    await nav.esperar(200)
    comprobar('Hogar: sin título, error visible', await nav.se_ve('#hogar-error-titulo'))
    await nav.evaluar('(f => { f.elements.titulo.value = "Tender la ropa"; f.requestSubmit(); })(document.querySelector("#form-tarea-hogar"))')
    await nav.esperar(600)
    tendida = await nav.evaluar('store.list("tasks").then(l => l.find(t => t.titulo === "Tender la ropa"))')
    comprobar('Hogar: tarea nueva con categoría Hogar, sin repetir ni fecha',
              tendida and tendida['categoria'] == 'hogar' and 'repetir' not in tendida and 'fecha' not in tendida)
    comprobar('Hogar: el foco vuelve al título para apuntar otra', await nav.evaluar('document.activeElement.id') == 'hogar-titulo')
    await nav.evaluar('(f => { f.elements.titulo.value = "Limpiar cristales"; f.elements.repetir.value = "1-meses"; f.requestSubmit(); })(document.querySelector("#form-tarea-hogar"))')
    await nav.esperar(600)
    cristales = await nav.evaluar('store.list("tasks").then(l => l.find(t => t.titulo === "Limpiar cristales"))')
    comprobar('Hogar: con «Cada mes» se repite (y empieza hoy)', cristales['repetir'] == {'cada': 1, 'unidad': 'meses'} and cristales['fecha'] == hoy)

    boton_editar = f'[data-accion="editar-tarea"][data-tarea-editar="{tendida["id"]}"]'
    await nav.pulsar(boton_editar, 500)
    comprobar('Editar: abre el formulario con el foco en el título',
              await nav.evaluar('document.activeElement.name') == 'titulo' and await nav.evaluar('!!document.querySelector("[data-formulario=editar-tarea]")'))
    await nav.evaluar('(f => { f.elements.titulo.value = "Tender y recoger la ropa"; f.elements.conFecha.click(); f.requestSubmit(); })(document.querySelector("[data-formulario=editar-tarea]"))')
    await nav.esperar(600)
    editada = await nav.evaluar(f'store.get("tasks", "{tendida["id"]}")')
    comprobar('Editar: guarda título y fecha', editada['titulo'] == 'Tender y recoger la ropa' and editada['fecha'] == hoy)
    comprobar('Editar: el foco vuelve a su botón «Editar»', await nav.evaluar('document.activeElement.dataset.claveFoco') == f'editar-{tendida["id"]}')
    await nav.pulsar(boton_editar, 500)
    await pulsar_si_hay(nav, '[data-formulario=editar-tarea] [data-accion="borrar-tarea-propia"]', 600)
    comprobar('Borrar: sin diálogo, con «Deshacer»', not await nav.evaluar('document.querySelector("#dialogo").open') and await nav.se_ve('#notificacion-accion'))
    comprobar('Borrar: la tarea desaparece', await nav.evaluar(f'store.get("tasks", "{tendida["id"]}")') is None)


async def probar_menu_hogar(nav):
    await abrir_subpestana_hogar(nav, 'menu')
    hoy = await nav.evaluar('obtenerHoy()')
    clave_hoy = f'{hoy}|comida'
    selector_hoy = f'select[data-hueco="{clave_hoy}"]'
    await nav.evaluar(js_elegir_en_desplegable(selector_hoy, 'plato:pl01'))
    await nav.esperar(500)
    comprobar('Menú: elegir un plato lo guarda en su hueco', await nav.evaluar(f'store.get("menu", "{hoy}").then(d => d.comida.platoId)') == 'pl01')
    await nav.evaluar(js_elegir_en_desplegable(selector_hoy, 'otro'))
    await nav.esperar(500)
    comprobar('«Otro plato…» abre un campo con el foco',
              await nav.evaluar('document.activeElement.name') == 'texto' and await nav.evaluar('!!document.activeElement.closest("[data-formulario=plato-otro]")'))
    await nav.evaluar('(f => { f.elements.texto.value = "Pisto manchego"; f.requestSubmit(); })(document.querySelector("[data-formulario=plato-otro]"))')
    await nav.esperar(500)
    comprobar('Plato escrito a mano: queda como nuevo y con etiqueta «(nuevo)»',
              await nav.evaluar(f'store.get("menu", "{hoy}").then(d => d.comida)') == {'texto': 'Pisto manchego', 'nuevo': True}
              and await nav.evaluar('!!document.querySelector(".etiqueta-nuevo")'))
    domingo_actual = await nav.evaluar('calcularSemana(obtenerHoy())[6]')
    comprobar('El aviso del plato nuevo solo sale desde el domingo', await nav.evaluar('!!document.querySelector(".aviso-plato-nuevo")') == (hoy == domingo_actual))
    await nav.evaluar(f'simularHoy("{domingo_actual}")')
    await nav.esperar(500)
    comprobar('El domingo sale «Añadir a mis platos / Descartar»', 'Pisto manchego' in (await nav.texto('.avisos-platos-nuevos') or ''))
    # Puede haber más platos nuevos esa semana (según el día, el ejemplo trae «Albóndigas»): se elige el del Pisto
    await nav.pulsar('[data-accion="plato-nuevo-anadir"][data-texto="Pisto manchego"]', 600)
    comprobar('«Añadir a mis platos» desde el aviso',
              await nav.evaluar('store.list("platos").then(l => l.some(p => p.nombre === "Pisto manchego" && !p.retirado))')
              and not await nav.evaluar('!!document.querySelector(\'[data-accion="plato-nuevo-anadir"][data-texto="Pisto manchego"]\')'))
    await nav.evaluar('simularHoy(null)')
    await nav.esperar(500)

    # Ingredientes: pinchar uno lo pasa a la compra (una vez); añadir y quitar del plato
    await nav.evaluar(js_elegir_en_desplegable(selector_hoy, 'plato:pl01'))
    await nav.esperar(500)
    boton_ingredientes = f'[data-accion="ver-ingredientes"][data-hueco="{clave_hoy}"]'
    await nav.pulsar(boton_ingredientes, 500)
    comprobar('«Ingredientes» despliega el panel',
              await nav.evaluar(f'document.querySelector({json.dumps(boton_ingredientes)}).getAttribute("aria-expanded")') == 'true' and await nav.se_ve('.panel-ingredientes'))
    comprobar('Los que ya están en la compra salen «en la lista»', 'Chorizo' in await nav.evaluar('[...document.querySelectorAll(".chip-ingrediente.en-lista")].map(e => e.textContent).join()'))
    compra_antes = await nav.evaluar('store.list("compra").then(l => l.length)')
    await nav.pulsar('[data-accion="ingrediente-a-compra"][data-ingrediente="Patata"]', 500)
    comprobar('Pinchar un ingrediente lo añade a la compra (y ya no se puede repetir)',
              await nav.evaluar('store.list("compra").then(l => l.length)') == compra_antes + 1
              and not await nav.evaluar('!!document.querySelector(\'[data-accion="ingrediente-a-compra"][data-ingrediente="Patata"]\')'))
    await nav.evaluar('(f => { f.elements.ingrediente.value = "Pimentón"; f.requestSubmit(); })(document.querySelector("[data-formulario=ingrediente-plato]"))')
    await nav.esperar(500)
    comprobar('Añadir un ingrediente desde el menú lo guarda en el plato', 'Pimentón' in await nav.evaluar('store.get("platos", "pl01").then(p => p.ingredientes)'))
    await nav.pulsar('[data-accion="alternar-quitar-ingredientes"]', 400)
    await nav.pulsar('[data-accion="quitar-ingrediente"][data-ingrediente="Pimentón"]', 500)
    comprobar('Quitar un ingrediente desde el menú', 'Pimentón' not in await nav.evaluar('store.get("platos", "pl01").then(p => p.ingredientes)'))
    comprobar('Nada se añade solo a la compra', await nav.evaluar('store.list("compra").then(l => l.length)') == compra_antes + 1)


async def probar_platos_hogar(nav):
    await abrir_subpestana_hogar(nav, 'platos')
    await nav.evaluar('(f => { f.elements.nombre.value = "Gazpacho"; f.elements.ingredientes.value = "Tomate, pepino, pimiento"; f.requestSubmit(); })(document.querySelector("#form-nuevo-plato"))')
    await nav.esperar(500)
    gazpacho = await nav.evaluar('store.list("platos").then(l => l.find(p => p.nombre === "Gazpacho"))')
    comprobar('Nuevo plato con ingredientes', gazpacho and gazpacho['ingredientes'] == ['Tomate', 'pepino', 'pimiento'])
    await nav.evaluar('(f => { f.elements.nombre.value = "gazpacho"; f.requestSubmit(); })(document.querySelector("#form-nuevo-plato"))')
    await nav.esperar(400)
    comprobar('Nuevo plato repetido: error visible', await nav.se_ve('#plato-error'))
    boton_plato = f'[data-accion="abrir-plato"][data-plato-id="{gazpacho["id"]}"]'
    await nav.pulsar(boton_plato, 400)
    comprobar('Abrir un plato enseña sus ingredientes', 'Ingredientes de Gazpacho' in await nav.texto('.plato-abierto'))
    await nav.pulsar('[data-accion="retirar-plato"]', 500)
    en_retirados = 'Gazpacho' in await nav.texto('.platos-retirados')
    sale_de_mis_platos = not await nav.evaluar(f'!!document.querySelector({json.dumps(boton_plato)})')
    await abrir_subpestana_hogar(nav, 'menu')   # Los desplegables del menú están en otra subpestaña
    sale_de_desplegables = not await nav.evaluar(f'!!document.querySelector(\'option[value="plato:{gazpacho["id"]}"]\')')
    comprobar('Retirar: sale de mis platos y de los desplegables, pero queda en «retirados»',
              sale_de_mis_platos and sale_de_desplegables and en_retirados)
    await abrir_subpestana_hogar(nav, 'platos')
    await nav.pulsar(f'[data-accion="recuperar-plato"][data-plato-id="{gazpacho["id"]}"]', 500)
    comprobar('Recuperar un plato retirado', await nav.evaluar(f'!!document.querySelector({json.dumps(boton_plato)})'))


async def probar_compra_hogar(nav):
    await abrir_subpestana_hogar(nav, 'menu')
    await nav.evaluar('(f => { f.elements.texto.value = "Café"; f.requestSubmit(); })(document.querySelector("#form-compra"))')
    await nav.esperar(500)
    cafe = await nav.evaluar('store.list("compra").then(l => l.find(a => a.texto === "Café"))')
    comprobar('Compra: añadir un artículo de texto libre', cafe is not None)
    casilla_cafe = f'[data-compra-id="{cafe["id"]}"]'
    await nav.pulsar(casilla_cafe, 500)
    comprobar('Compra: marcar un artículo (y se tacha)',
              await nav.evaluar(f'store.get("compra", "{cafe["id"]}").then(a => a.marcado)') is True
              and await nav.evaluar(f'document.querySelector({json.dumps(casilla_cafe)}).closest(".casilla").classList.contains("marcado")'))
    total = await nav.evaluar('store.list("compra").then(l => l.length)')
    await nav.evaluar('window.copiadoEnPrueba = null; copiarAlPortapapeles = async (texto) => { window.copiadoEnPrueba = texto; return true; }; 0')
    await nav.pulsar('[data-accion="copiar-compra"]', 400)
    comprobar('Copiar lista: copia un artículo por línea', 'Café' in (await nav.evaluar('window.copiadoEnPrueba') or '').split('\n'))
    comprobar('Tras copiar pregunta: dejarla, quitar lo marcado o vaciar',
              await nav.evaluar('[...document.querySelectorAll("#dialogo-botones button")].map(b => b.textContent).join("|")') == 'Dejarla como está|Quitar solo lo marcado|Vaciar la lista')
    await nav.pulsar_opcion_dialogo(-1, 500)
    comprobar('«Dejarla como está» no quita nada', await nav.evaluar('store.list("compra").then(l => l.length)') == total)
    await nav.pulsar('[data-accion="copiar-compra"]', 400)
    await nav.pulsar_opcion_dialogo(0, 600)
    comprobar('«Quitar solo lo marcado»', await nav.evaluar('store.list("compra").then(l => l.length)') == total - 1
              and await nav.evaluar(f'store.get("compra", "{cafe["id"]}")') is None)
    await nav.evaluar('copiarAlPortapapeles = async () => false; 0')
    await nav.pulsar('[data-accion="copiar-compra"]', 500)
    comprobar('Si no se puede copiar, enseña el texto para copiarlo a mano',
              await nav.se_ve('#texto-copia-manual') and await nav.evaluar('document.activeElement.id') == 'texto-copia-manual')
    await nav.pulsar('[data-accion="copia-manual-hecha"]', 400)
    await nav.pulsar_opcion_dialogo(1, 600)
    comprobar('«Vaciar la lista»', await nav.evaluar('store.list("compra").then(l => l.length)') == 0 and not await nav.se_ve('#texto-copia-manual'))


async def probar_botones_semana(nav):
    await abrir_subpestana_hogar(nav, 'menu')
    await nav.pulsar('[data-accion="semana-siguiente"]', 500)
    lunes_siguiente = await nav.evaluar('obtenerSemanaMenu()[0]')
    contar = f'store.list("menu").then(l => contarPlatosApuntados(l, calcularSemana("{lunes_siguiente}")))'
    await nav.pulsar('[data-accion="copiar-semana-pasada"]', 600)
    comprobar('Botón «Copiar la semana pasada»', await nav.evaluar(contar) > 0)
    await nav.pulsar('[data-accion="limpiar-semana"]', 300)
    comprobar('«Limpiar la semana» pide confirmación', await nav.evaluar('document.querySelector("#dialogo").open'))
    await nav.pulsar_opcion_dialogo(0, 600)
    comprobar('«Limpiar la semana» deja la semana vacía', await nav.evaluar(contar) == 0)
    await nav.pulsar('[data-accion="semana-anterior"]', 500)
    comprobar('«Semana siguiente: …» cuenta lo apuntado', 'Semana siguiente: nada apuntado todavía' in await nav.texto('main'))
    await nav.pulsar('[data-accion="semana-actual"]', 500)
    # Atajo ← / →: cambian de semana con el foco en la tarjeta del menú; en un campo de texto no
    semana_hoy = await nav.evaluar('obtenerSemanaMenu()[0]')
    await nav.evaluar('document.querySelector("[data-accion=semana-siguiente]").focus()')
    await pulsar_tecla(nav, 'ArrowRight', 39)
    comprobar('Menú: → pasa a la semana siguiente y el foco queda en su flecha',
              await nav.evaluar('obtenerSemanaMenu()[0]') == await nav.evaluar(f'sumarDias("{semana_hoy}", 7)')
              and await nav.evaluar('document.activeElement.dataset.claveFoco') == 'menu-semana-siguiente')
    await pulsar_tecla(nav, 'ArrowLeft', 37)
    comprobar('Menú: ← vuelve a la semana anterior', await nav.evaluar('obtenerSemanaMenu()[0]') == semana_hoy)
    await nav.evaluar('(() => { const campo = document.createElement("input"); campo.type = "text"; campo.id = "campo-prueba-flechas"; document.querySelector("[data-plegable=menu-semana]").append(campo); campo.focus(); })()')
    await nav.esperar(300)
    await pulsar_tecla(nav, 'ArrowRight', 39)
    comprobar('Menú: → en un campo de texto no cambia la semana', await nav.evaluar('obtenerSemanaMenu()[0]') == semana_hoy)
    await nav.evaluar('document.querySelector("#campo-prueba-flechas").remove(); 0')


async def probar_pagina_hogar(nav, carpeta):
    await abrir_subpestana_hogar(nav, 'tareas', 600)
    await probar_tareas_hogar(nav)
    await probar_menu_hogar(nav)
    await probar_platos_hogar(nav)
    await probar_borrar_plato(nav)
    await probar_compra_hogar(nav)
    await probar_botones_semana(nav)
    await nav.captura(os.path.join(carpeta, 'hogar-escritorio.png'))


async def probar_borrar_plato(nav):
    """«Platos retirados» › «Borrar para siempre»: sin cuadro del navegador, con «Deshacer». Los huecos de días pasados
    y de hoy conservan su nombre como texto; los de días futuros se vacían. «Deshacer» devuelve el plato con su mismo
    id y solo los huecos que siguen como los dejó el borrado. «Hoy» es el día de Madrid (también cerca de medianoche)."""
    nombres = ['platos', 'menu', 'compra']
    copia = await nav.evaluar(f'Promise.all({json.dumps(nombres)}.map(c => store.list(c)))')
    hoy = await evaluar_o_nada(nav, 'obtenerHoyEnMadrid()') or await nav.evaluar('obtenerHoy()')   # Con el código anterior no existe
    pasado, pasado2, otro_dia = dia_mas(hoy, -10), dia_mas(hoy, -3), dia_mas(hoy, -9)
    futuro, futuro2, futuro3 = dia_mas(hoy, 5), dia_mas(hoy, 6), dia_mas(hoy, 1)
    plato = {'id': 'plato-para-borrar', 'nombre': 'Guiso inventado', 'ingredientes': ['Patata inventada', 'Laurel'], 'retirado': True}
    dia = lambda fecha, comida, cena: f'await store.set("menu", "{fecha}", {{ id: "{fecha}", fecha: "{fecha}", comida: {comida}, cena: {cena} }});'
    borrar, sigue = '{ platoId: "plato-para-borrar" }', '{ platoId: "plato-que-sigue" }'
    await nav.evaluar(f'''(async () => {{
        await store.set("platos", "plato-para-borrar", {json.dumps(plato, ensure_ascii=False)});
        await store.set("platos", "plato-que-sigue", {{ id: "plato-que-sigue", nombre: "Sopa inventada", ingredientes: [], retirado: false }});
        {dia(pasado, borrar, sigue)}
        {dia(pasado2, borrar, 'null')}
        {dia(hoy, 'null', borrar)}
        {dia(futuro, borrar, 'null')}
        {dia(futuro2, borrar, sigue)}
        {dia(futuro3, 'null', borrar)}
        {dia(otro_dia, '{ texto: "Plato a mano inventado", nuevo: false }', 'null')}
        await store.set("compra", "compra-guiso", {{ id: "compra-guiso", texto: "Guiso inventado", marcado: false }});
    }})()''')
    compra_antes = await nav.evaluar('store.list("compra")')
    await nav.evaluar('window.__confirmaciones = 0; window.__confirmReal = window.confirm; window.confirm = () => { window.__confirmaciones++; return true; }; location.hash = "#hogar/platos"')
    await nav.esperar(800)
    await nav.evaluar('document.querySelector("details.platos-retirados")?.setAttribute("open", "")')
    boton = await evaluar_o_nada(nav, '(b => b ? { texto: b.textContent.trim(), alto: b.getBoundingClientRect().height } : null)(document.querySelector(\'[data-accion="borrar-plato"][data-plato-id="plato-para-borrar"]\'))')
    comprobar('Borrar plato: en «Platos retirados» cada uno tiene «Borrar para siempre» (44 px)',
              bool(boton) and boton['texto'] == 'Borrar para siempre' and boton['alto'] >= 44, str(boton))
    await nav.evaluar('document.querySelector("#notificacion-texto").textContent = ""; document.querySelector(\'[data-accion="borrar-plato"][data-plato-id="plato-para-borrar"]\')?.click(); 0')
    await nav.esperar(700)
    aviso = await nav.evaluar('document.querySelector("#notificacion-texto").textContent')
    # Lo que viene después solo tiene sentido si de verdad se ha borrado (si no, pasaría sin probar nada)
    borrado = await nav.evaluar('store.get("platos", "plato-para-borrar")') is None
    fila = await evaluar_o_nada(nav, '''(li => li ? { texto: li.textContent.replace(/\\s+/g, " ").trim(), rol: li.getAttribute("role"),
        boton: li.querySelector("button")?.textContent, alto: li.querySelector("button")?.getBoundingClientRect().height } : null)(document.querySelector('[data-fila-retirada="plato-para-borrar"]'))''')
    comprobar('Borrar plato: se borra al momento, sin cuadro del navegador ni diálogo, y la fila dice «Borrado» con su «Deshacer» (44 px, role="status"); el aviso general no repite el mensaje',
              borrado and await nav.evaluar('window.__confirmaciones') == 0
              and not await nav.evaluar('document.querySelector("#dialogo").open')
              and bool(fila) and fila['texto'].startswith('Borrado «Guiso inventado»') and fila['boton'] == 'Deshacer' and fila['rol'] == 'status' and fila['alto'] >= 44
              and 'Guiso inventado' not in aviso and await nav.evaluar('document.querySelector("#notificacion-accion").hidden'), f'{fila} / {aviso}')
    menu = {d['id']: d for d in await nav.evaluar('store.list("menu")')}
    como_texto = {'texto': 'Guiso inventado', 'nuevo': False}
    comprobar('Borrar plato: los huecos de días pasados y de hoy conservan su nombre como texto',
              borrado and menu.get(pasado, {}).get('comida') == como_texto and menu.get(pasado2, {}).get('comida') == como_texto
              and menu.get(hoy, {}).get('cena') == como_texto, json.dumps([menu.get(pasado), menu.get(pasado2), menu.get(hoy)], ensure_ascii=False))
    comprobar('Borrar plato: los huecos de días futuros se vacían (sin plato ni texto), y un día que se queda sin nada no se guarda',
              borrado and futuro not in menu and futuro3 not in menu and menu.get(futuro2, {}).get('comida') is None
              and menu.get(futuro2, {}).get('cena') == {'platoId': 'plato-que-sigue'}, json.dumps([menu.get(futuro), menu.get(futuro2), menu.get(futuro3)], ensure_ascii=False))
    comprobar('Borrar plato: lo demás no se toca (otro plato en el mismo día, un plato escrito a mano, la lista de la compra)',
              borrado and menu.get(pasado, {}).get('cena') == {'platoId': 'plato-que-sigue'} and menu.get(otro_dia, {}).get('comida') == {'texto': 'Plato a mano inventado', 'nuevo': False}
              and await nav.evaluar('store.list("compra")') == compra_antes)
    menu_semana = await nav.evaluar('document.querySelector("[aria-labelledby=titulo-menu]")?.textContent || ""')
    comprobar('Borrar plato: el menú nunca enseña «Plato borrado»', borrado and 'Plato borrado' not in menu_semana)

    # Cambios hechos entre tanto: «Deshacer» no los pisa
    await nav.evaluar(f'''(async () => {{
        const p = await store.get("menu", "{pasado}"); await store.set("menu", p.id, {{ ...p, cena: {{ texto: "Cambiado entre tanto", nuevo: false }} }});
        const p2 = await store.get("menu", "{pasado2}"); await store.set("menu", p2.id, {{ ...p2, comida: {{ texto: "Otro texto puesto a mano", nuevo: false }} }});
        const f2 = await store.get("menu", "{futuro2}"); await store.set("menu", f2.id, {{ ...f2, comida: {{ platoId: "plato-que-sigue" }} }});
    }})()''')
    await nav.evaluar('document.querySelector(\'[data-accion="deshacer-borrar-plato"][data-plato-id="plato-para-borrar"]\')?.click(); 0')
    await nav.esperar(700)
    vuelto = await nav.evaluar('store.get("platos", "plato-para-borrar")')
    menu = {d['id']: d for d in await nav.evaluar('store.list("menu")')}
    comprobar('Borrar plato: «Deshacer» lo devuelve con su MISMO id, retirado y con sus ingredientes',
              borrado and vuelto == plato, json.dumps(vuelto, ensure_ascii=False))
    comprobar('Borrar plato: «Deshacer» devuelve al plato los huecos pasados y de hoy que siguen con su texto, y los futuros que siguen vacíos',
              borrado and menu.get(pasado, {}).get('comida') == {'platoId': 'plato-para-borrar'} and menu.get(hoy, {}).get('cena') == {'platoId': 'plato-para-borrar'}
              and menu.get(futuro, {}).get('comida') == {'platoId': 'plato-para-borrar'} and menu.get(futuro3, {}).get('cena') == {'platoId': 'plato-para-borrar'},
              json.dumps([menu.get(pasado), menu.get(hoy), menu.get(futuro), menu.get(futuro3)], ensure_ascii=False))
    comprobar('Borrar plato: «Deshacer» no pisa lo cambiado entre tanto (otro texto en un hueco pasado, otro plato en uno futuro, otro hueco del mismo día)',
              borrado and menu.get(pasado2, {}).get('comida') == {'texto': 'Otro texto puesto a mano', 'nuevo': False}
              and menu.get(futuro2, {}).get('comida') == {'platoId': 'plato-que-sigue'}
              and menu.get(pasado, {}).get('cena') == {'texto': 'Cambiado entre tanto', 'nuevo': False}, json.dumps([menu.get(pasado2), menu.get(futuro2), menu.get(pasado)], ensure_ascii=False))

    # «Hoy» es el día de Madrid, también cerca de medianoche y con el dispositivo en otra zona horaria (UTC)
    await nav.enviar('Emulation.setTimezoneOverride', timezoneId='UTC')
    dias = await evaluar_o_nada(nav, '''(() => { const real = obtenerMomentoActual, simulado = hoySimulado; hoySimulado = null;
        const en = (momento) => { obtenerMomentoActual = () => momento; return [obtenerHoyEnMadrid(), fechaAISO(new Date(momento))]; };
        try { return [en("2026-11-09T22:59:00.000Z"), en("2026-11-09T23:30:00.000Z"), en("2026-07-09T22:30:00.000Z")]; }
        finally { obtenerMomentoActual = real; hoySimulado = simulado; } })()''')
    comprobar('Borrar plato: «hoy» es el día de Madrid (23:30 UTC de noviembre ya es el día siguiente; en verano, 22:30 UTC también) aunque el dispositivo esté en UTC',
              dias == [['2026-11-09', '2026-11-09'], ['2026-11-10', '2026-11-09'], ['2026-07-10', '2026-07-09']], str(dias))
    medianoche = await evaluar_o_nada(nav, '''(async () => {
        const real = obtenerMomentoActual, simulado = hoySimulado; hoySimulado = null;
        obtenerMomentoActual = () => "2026-11-09T23:30:00.000Z";   // 0:30 del 10 en Madrid; en el dispositivo (UTC), aún día 9
        try {
            await store.set("platos", "plato-medianoche", { id: "plato-medianoche", nombre: "Plato de medianoche", ingredientes: [], retirado: true });
            await store.set("menu", "2026-11-10", { id: "2026-11-10", fecha: "2026-11-10", comida: { platoId: "plato-medianoche" }, cena: null });
            await store.set("menu", "2026-11-11", { id: "2026-11-11", fecha: "2026-11-11", comida: { platoId: "plato-medianoche" }, cena: { platoId: "plato-que-sigue" } });
            await borrarPlatoParaSiempre("plato-medianoche");
            return [await store.get("menu", "2026-11-10"), await store.get("menu", "2026-11-11")].map(d => d && d.comida);
        } finally { obtenerMomentoActual = real; hoySimulado = simulado; }
    })()''')
    await nav.enviar('Emulation.setTimezoneOverride', timezoneId='')
    comprobar('Borrar plato: a las 0:30 en Madrid (día 10; el dispositivo en UTC aún dice 9), el hueco del 10 es de hoy (conserva el texto) y el del 11 se vacía',
              medianoche == [{'texto': 'Plato de medianoche', 'nuevo': False}, None], str(medianoche))

    await probar_deshacer_en_fila(nav)

    # Se deja en Hogar, como estaba: las pruebas siguientes de Hogar siguen ahí
    await nav.evaluar('window.confirm = window.__confirmReal; location.hash = "#hogar/platos"')
    await nav.evaluar(f'''(async (nombres, copia) => {{
        for (const [i, nombre] of nombres.entries()) {{
            for (const doc of await store.list(nombre)) await store.remove(nombre, doc.id);
            for (const doc of copia[i]) await store.set(nombre, doc.id, doc);
        }}
    }})({json.dumps(nombres)}, {json.dumps(copia)})''')
    await nav.esperar(500)

async def probar_deshacer_en_fila(nav):
    """«Borrar para siempre»: la fila pasa a «Borrado «X» · Deshacer» y dura 10 s (el temporizador se simula: se captura
    y se dispara a mano). Cada fila tiene el suyo; «Deshacer» restaura y lleva el foco a «Borrar para siempre»; si la
    fila caduca con el foco dentro, el foco pasa al siguiente plato retirado o al título «Mis platos»."""
    await nav.evaluar('''(async () => {
        for (const [id, nombre] of [["plato-fila-a", "Arroz inventado"], ["plato-fila-b", "Berenjena inventada"], ["plato-fila-c", "Croquetas inventadas"]])
            await store.set("platos", id, { id, nombre, ingredientes: [], retirado: true });
        window.__temporizadores = [];
        window.__setTimeoutReal = window.setTimeout;
        window.setTimeout = (funcion, ms, ...resto) => ms === 10000 ? (window.__temporizadores.push({ funcion, ms }), 0) : window.__setTimeoutReal(funcion, ms, ...resto);
        location.hash = "#hogar/platos";
    })()''')
    await nav.esperar(800)
    await nav.evaluar('document.querySelector("details.platos-retirados:not([open]) summary")?.click(); 0')   # Con el clic se apunta que está abierto, como hace una persona
    foco = "document.activeElement.dataset.accion + '|' + document.activeElement.dataset.platoId"
    def boton(accion, plato):
        return f'document.querySelector(\'[data-accion="{accion}"][data-plato-id="{plato}"]\')'
    await nav.evaluar(f'{boton("borrar-plato", "plato-fila-a")}.focus(); {boton("borrar-plato", "plato-fila-a")}.click(); 0')   # focus() real: así el foco sale de verdad del botón que desaparece
    await nav.esperar(700)
    filas = await nav.evaluar('[...document.querySelectorAll("[data-fila-retirada]")].map(f => f.dataset.filaRetirada + ":" + (f.classList.contains("plato-borrado") ? "borrada" : "normal"))')
    comprobar('Deshacer en fila: tras borrar, la fila de ese plato sale como «Borrado» y las demás siguen normales',
              'plato-fila-a:borrada' in filas and 'plato-fila-b:normal' in filas, str(filas))
    comprobar('Deshacer en fila: tras borrar, el foco está en el «Deshacer» de esa fila',
              await nav.evaluar(foco) == 'deshacer-borrar-plato|plato-fila-a', await nav.evaluar(foco))
    # El número del resumen cuenta también las filas «Borrado» (antes salía «(0)» si solo había filas así)
    resumen = await nav.evaluar('document.querySelector("details.platos-retirados summary").textContent')
    filas_totales = await nav.evaluar('document.querySelectorAll("[data-fila-retirada]").length')
    comprobar('Deshacer en fila: «Platos retirados (N)» cuenta también las filas «Borrado»',
              f'({filas_totales})' in resumen, f'{resumen} / {filas_totales} filas')
    await nav.evaluar(f'{boton("borrar-plato", "plato-fila-b")}.click(); 0')
    await nav.esperar(700)
    temporizadores = await nav.evaluar('window.__temporizadores.map(t => t.ms)')
    comprobar('Deshacer en fila: cada fila borrada tiene su propio «Deshacer» y su temporizador de 10 s',
              temporizadores == [10000, 10000] and await nav.evaluar('document.querySelectorAll(".plato-borrado [data-accion=deshacer-borrar-plato]").length') == 2, str(temporizadores))
    # «Deshacer» en la fila A: el plato vuelve y el foco, a su «Borrar para siempre»
    await nav.evaluar(f'{boton("deshacer-borrar-plato", "plato-fila-a")}.click(); 0')
    await nav.esperar(700)
    vuelto = await nav.evaluar('store.get("platos", "plato-fila-a")')
    comprobar('Deshacer en fila: «Deshacer» devuelve el plato (retirado) y el foco va a su «Borrar para siempre»',
              bool(vuelto) and vuelto['retirado'] is True and await nav.evaluar(foco) == 'borrar-plato|plato-fila-a', f'{vuelto} / {await nav.evaluar(foco)}')
    # La fila B caduca con el foco dentro: el foco pasa al siguiente plato retirado (Croquetas)
    await nav.evaluar(f'{boton("deshacer-borrar-plato", "plato-fila-b")}.focus(); window.__temporizadores[1].funcion(); 0')   # El [0] es el de la fila A; el aviso de «Deshacer» de arriba también usa 10 s, pero va después
    await nav.esperar(700)
    comprobar('Deshacer en fila: a los 10 s la fila desaparece, el borrado queda firme y el foco pasa al siguiente plato retirado',
              await nav.evaluar('store.get("platos", "plato-fila-b")') is None and await nav.evaluar('!document.querySelector("[data-fila-retirada=plato-fila-b]")')
              and await nav.evaluar(foco) == 'borrar-plato|plato-fila-c', await nav.evaluar(foco))
    await nav.evaluar('''(async () => { for (const plato of await store.list("platos")) if (plato.retirado && !["plato-fila-a", "plato-fila-c"].includes(plato.id)) await store.remove("platos", plato.id); })()''')
    await nav.esperar(700)
    # Quedan A y C: si caduca la fila C (la última) con el foco dentro, el foco va a «Platos retirados»
    await nav.evaluar(f'{boton("borrar-plato", "plato-fila-c")}.focus(); {boton("borrar-plato", "plato-fila-c")}.click(); 0')
    await nav.esperar(700)
    await nav.evaluar(f'{boton("deshacer-borrar-plato", "plato-fila-c")}.focus(); window.__temporizadores.at(-1).funcion(); 0')
    await nav.esperar(700)
    comprobar('Deshacer en fila: si caduca la última fila con el foco dentro y queda otro plato, el foco va a «Platos retirados»',
              await nav.evaluar('document.activeElement.dataset.claveFoco') == 'platos-retirados', await nav.evaluar('document.activeElement.dataset.claveFoco'))
    # Una sola plato retirado: si caduca su fila con el foco dentro, el foco va al título «Mis platos» (tabindex -1)
    await nav.evaluar('''(async () => { for (const plato of await store.list("platos")) if (plato.retirado) await store.remove("platos", plato.id);
        await store.set("platos", "plato-fila-d", { id: "plato-fila-d", nombre: "Zanahorias inventadas", ingredientes: [], retirado: true }); })()''')
    await nav.esperar(700)
    await nav.evaluar(f'{boton("borrar-plato", "plato-fila-d")}.click(); 0')
    await nav.esperar(700)
    await nav.evaluar(f'{boton("deshacer-borrar-plato", "plato-fila-d")}.focus(); window.__temporizadores.at(-1).funcion(); 0')
    await nav.esperar(700)
    comprobar('Deshacer en fila: si caduca la única fila con el foco dentro, el foco va al título «Mis platos»',
              await nav.evaluar('document.activeElement.id') == 'titulo-platos', await nav.evaluar('document.activeElement.id'))
    await nav.evaluar('window.setTimeout = window.__setTimeoutReal; 0')


async def probar_hogar_movil(nav, carpeta):
    await nav.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
    await nav.evaluar('location.hash = "#hogar/menu"; location.reload()')
    await nav.esperar(1500)
    # Cada subpestaña se mira por separado: sin scroll horizontal y con objetivos táctiles de 44 px
    for subpestana in ('tareas', 'menu', 'platos', 'balance'):
        await abrir_subpestana_hogar(nav, subpestana)
        ancho = await nav.evaluar('document.documentElement.scrollWidth')
        comprobar(f'Hogar móvil ({subpestana}): sin scroll horizontal', ancho <= ANCHO_MOVIL, str(ancho))
        # Margen de medio píxel: el navegador a veces mide 43,99997 px en una caja de 44 px (redondeo, no un fallo)
        pequenos = await nav.evaluar(f'[...document.querySelectorAll("main button, main select, main input:not([type=checkbox]):not([type=radio]), main .opciones-chip span, main .casilla")].filter(e => e.offsetParent).filter(e => e.getBoundingClientRect().height < {TOQUE_MINIMO_PX} - 0.5).map(e => e.className || e.tagName)')
        comprobar(f'Hogar móvil ({subpestana}): objetivos táctiles ≥ {TOQUE_MINIMO_PX} px', len(pequenos) == 0, str(pequenos[:5]))
    await abrir_subpestana_hogar(nav, 'menu')
    comprobar('Hogar móvil: cada hueco dice si es comida o cena', await nav.evaluar('getComputedStyle(document.querySelector(".casilla-menu-etiqueta")).display') != 'none')
    await nav.captura(os.path.join(carpeta, 'hogar-movil.png'))
    await nav.enviar('Emulation.clearDeviceMetricsOverride')


# ---------------------------------------------------------------------------
# Etapa 3b: balance del mes
# ---------------------------------------------------------------------------

EURO = '\xa0€'  # El panel separa el símbolo con un espacio que no se parte


async def probar_formato_importes(nav):
    casos_lectura = [
        ('1.234,56', 123456), ('12,5', 1250), ('12', 1200), ('12 €', 1200), ('12.50', 1250),
        ('12.500', 1250000), ('1.234', 123400), ('0,05', 5),
        ('0', None), ('abc', None), ('12,345', None), ('-5', None), ('1.23.4', None), ('', None)
    ]
    for texto, esperado in casos_lectura:
        obtenido = await nav.evaluar(f'leerImporte({json.dumps(texto)})')
        comprobar(f'Leer importe «{texto}» = {esperado}', obtenido == esperado, str(obtenido))
    casos_formato = [
        ('formatearImporte(123456)', '1.234,56' + EURO),
        ('formatearImporte(5)', '0,05' + EURO),
        ('formatearImporte(100000000)', '1.000.000,00' + EURO),
        ('formatearImporte(-500)', '−5,00' + EURO),
        ('formatearImporte(23000, { conSigno: true })', '+230,00' + EURO),
        ('formatearImporteParaCampo(123456)', '1.234,56'),
    ]
    for expresion, esperado in casos_formato:
        obtenido = await nav.evaluar(expresion)
        comprobar(f'Formato: {expresion} = «{esperado}»', obtenido == esperado, repr(obtenido))
    comprobar('Céntimos: 0,10 + 0,20 da 0,30 exacto', await nav.evaluar('formatearImporte(leerImporte("0,10") + leerImporte("0,20"))') == '0,30' + EURO)


async def probar_meses_balance(nav):
    casos = [('2027-02', 31, '2027-02-28'), ('2028-02', 31, '2028-02-29'), ('2026-04', 31, '2026-04-30'),
             ('2026-01', 31, '2026-01-31'), ('2026-11', 10, '2026-11-10')]
    for mes, dia, esperado in casos:
        obtenido = await nav.evaluar(f'fechaDeDiaEnMes("{mes}", {dia})')
        comprobar(f'Día {dia} en {mes} = {esperado}', obtenido == esperado, obtenido)
    comprobar('Marcar algo de un mes pasado: su último día', await nav.evaluar('fechaParaMarcarEnMes("2027-02", "2027-03-05")') == '2027-02-28')
    comprobar('Marcar algo de un mes futuro: su día 1', await nav.evaluar('fechaParaMarcarEnMes("2026-12", "2026-11-05")') == '2026-12-01')
    comprobar('Marcar algo del mes actual: hoy', await nav.evaluar('fechaParaMarcarEnMes("2026-11", "2026-11-05")') == '2026-11-05')
    comprobar('Ingreso con día previsto 31 en un mes de 30 días', await nav.evaluar('fechaDeIngreso({ mes: "2026-11", diaPrevisto: 31 })') == '2026-11-30')


async def probar_reglas_balance(nav):
    for gastado, disponible, esperado in [(79, 100, 'normal'), (80, 100, 'cerca'), (100, 100, 'cerca'),
                                          (101, 100, 'pasado'), (0, -10, 'pasado'), (0, 0, 'normal')]:
        obtenido = await nav.evaluar(f'calcularEstadoDisponible({gastado}, {disponible})')
        comprobar(f'Umbral: {gastado} de {disponible} = {esperado}', obtenido == esperado, obtenido)
    separados = {
        'ingresos': [{'importeCentimos': 90000, 'cobrado': True}, {'importeCentimos': 10000, 'cobrado': False}],
        'fijos': [{'importeCentimos': 35000, 'pagado': True, 'categoria': 'Vivienda'}, {'importeCentimos': 20000, 'pagado': False, 'categoria': 'Cuenta conjunta'}],
        'variables': [{'importeCentimos': 5000, 'categoria': 'Ocio'}]
    }
    resumen = await nav.evaluar(f'calcularResumenMes({json.dumps(separados)})')
    comprobar('Resumen: Ingresos cuenta solo lo cobrado; lo pendiente es «Previsto»', resumen['ingresosCobrados'] == 90000 and resumen['ingresosPrevistos'] == 10000)
    comprobar('Resumen: Gastos cuenta lo pagado y los variables', resumen['gastosPagados'] == 40000 and resumen['gastosPrevistos'] == 20000)
    comprobar('Resumen: Balance = cobrado − pagado', resumen['balance'] == 50000)
    comprobar('Resumen: Disponible = todos los ingresos − todos los fijos', resumen['disponible'] == 45000 and resumen['porcentajeGastado'] == 11, str(resumen))
    categorias = await nav.evaluar(f'calcularGastoPorCategoria({json.dumps(separados["fijos"])}, {json.dumps(separados["variables"])}).map(c => c.categoria).join()')
    comprobar('Gasto por categoría: de mayor a menor', categorias == 'Vivienda,Cuenta conjunta,Ocio', categorias)


async def probar_plantillas(nav):
    # Meses lejanos (2031) para no tocar los del ejemplo; «mes actual» se pasa como parámetro
    fijos_de = lambda mes: f'store.list("gastos").then(l => l.filter(g => g.tipo === "fijo" && g.mes === "{mes}"))'
    plantillas = await nav.evaluar('store.list("gastosFijosPlantilla").then(l => l.length)')
    await nav.evaluar('crearMovimiento({ tipo: "fijo", mes: "2031-01", concepto: "Gimnasio", importeCentimos: 3000, categoria: "Ocio", marcado: false, repetirCadaMes: true }, "2031-01-05")')
    gimnasio = await nav.evaluar('store.list("gastos").then(l => l.find(g => g.concepto === "Gimnasio"))')
    comprobar('«Se repite cada mes» crea la plantilla', gimnasio['plantillaId'] and await nav.evaluar('store.list("gastosFijosPlantilla").then(l => l.length)') == plantillas + 1)
    comprobar('Abrir un mes futuro copia las plantillas sin pagar', await nav.evaluar('asegurarFijosDelMes("2031-02", "2031-01")') is True
              and len(await nav.evaluar(fijos_de('2031-02'))) == plantillas + 1
              and not any(g['pagado'] for g in await nav.evaluar(fijos_de('2031-02'))))
    comprobar('Abrirlo otra vez no duplica', await nav.evaluar('asegurarFijosDelMes("2031-02", "2031-01")') is False and len(await nav.evaluar(fijos_de('2031-02'))) == plantillas + 1)
    alquiler_feb = next(g for g in await nav.evaluar(fijos_de('2031-02')) if g['concepto'] == 'Alquiler')
    await nav.evaluar(f'borrarMovimiento("gastos", "{alquiler_feb["id"]}")')
    await nav.evaluar('asegurarFijosDelMes("2031-02", "2031-01")')
    comprobar('Un fijo borrado de un mes no reaparece', not any(g['concepto'] == 'Alquiler' for g in await nav.evaluar(fijos_de('2031-02'))))
    comprobar('Nunca se copian plantillas en un mes pasado', await nav.evaluar('asegurarFijosDelMes("2030-12", "2031-01")') is False and len(await nav.evaluar(fijos_de('2030-12'))) == 0)

    # Editar con «Aplicar también a los meses siguientes»: plantilla y meses futuros sin pagar
    await nav.evaluar('asegurarFijosDelMes("2031-03", "2031-01")')
    gimnasio_marzo = next(g for g in await nav.evaluar(fijos_de('2031-03')) if g['concepto'] == 'Gimnasio')
    await nav.evaluar(f'alternarMovimientoMarcado("gastos", "{gimnasio_marzo["id"]}", "2031-03-02")')
    await nav.evaluar(f'editarMovimiento("gastos", "{gimnasio["id"]}", {{ concepto: "Gimnasio", importeCentimos: 3500, categoria: "Ocio" }}, {{ aplicarSiguientes: true }})')
    importe_de = lambda mes: f'store.list("gastos").then(l => l.find(g => g.concepto === "Gimnasio" && g.mes === "{mes}").importeCentimos)'
    comprobar('Editar y aplicar: cambia la plantilla', await nav.evaluar(f'store.get("gastosFijosPlantilla", "{gimnasio["plantillaId"]}").then(p => p.importeCentimos)') == 3500)
    comprobar('Editar y aplicar: cambia los meses futuros sin pagar', await nav.evaluar(importe_de('2031-02')) == 3500)
    comprobar('Editar y aplicar: no toca un mes ya pagado', await nav.evaluar(importe_de('2031-03')) == 3000)
    await nav.evaluar(f'editarMovimiento("gastos", "{gimnasio["id"]}", {{ concepto: "Gimnasio", importeCentimos: 4000, categoria: "Ocio" }}, {{ aplicarSiguientes: false }})')
    comprobar('Editar sin aplicar: solo este mes', await nav.evaluar(importe_de('2031-01')) == 4000 and await nav.evaluar(importe_de('2031-02')) == 3500)

    # Un fijo nuevo que se repite llega también a los meses futuros ya abiertos
    await nav.evaluar('crearMovimiento({ tipo: "fijo", mes: "2031-01", concepto: "Seguro", importeCentimos: 2000, categoria: "Otros", marcado: false, repetirCadaMes: true }, "2031-01-05")')
    comprobar('Fijo nuevo que se repite: también en los meses futuros ya abiertos', any(g['concepto'] == 'Seguro' for g in await nav.evaluar(fijos_de('2031-02'))))

    # Borrar «este mes y los siguientes»: plantilla fuera, futuros sin pagar fuera, pagados se quedan
    await nav.evaluar(f'borrarMovimiento("gastos", "{gimnasio["id"]}", {{ tambienSiguientes: true }})')
    comprobar('Borrar y los siguientes: quita la plantilla', await nav.evaluar(f'store.get("gastosFijosPlantilla", "{gimnasio["plantillaId"]}")') is None)
    comprobar('Borrar y los siguientes: quita los futuros sin pagar y deja los pagados',
              not any(g['concepto'] == 'Gimnasio' for g in await nav.evaluar(fijos_de('2031-02')))
              and any(g['concepto'] == 'Gimnasio' for g in await nav.evaluar(fijos_de('2031-03'))))
    seguro = await nav.evaluar('store.list("gastos").then(l => l.find(g => g.concepto === "Seguro" && g.mes === "2031-01"))')
    await nav.evaluar(f'borrarMovimiento("gastos", "{seguro["id"]}", {{ tambienSiguientes: true }})')


async def probar_pagina_balance(nav, carpeta):
    await abrir_subpestana_hogar(nav, 'balance', 700)
    mes = await nav.evaluar('obtenerMesActual()')
    resumen_js = 'leerTodasLasColecciones().then(d => calcularResumenMes(separarMovimientosDelMes(d, obtenerMesActual())))'
    comprobar('Balance: título del mes actual', await nav.evaluar('formatearMes(obtenerMesActual())') in await nav.texto('#titulo-balance + .navegacion-semana'))
    resumen = await nav.evaluar(resumen_js)
    comprobar('Balance: las cifras de la pantalla salen de los datos',
              await nav.evaluar(f'formatearImporte({resumen["balance"]}, {{ conSigno: true }})') in await nav.texto('.cifras-balance'))

    # «Añadir movimiento»: el botón de la cabecera lleva al formulario
    await nav.pulsar('[data-accion="ir-a-movimiento"]', 300)
    comprobar('«Añadir movimiento» lleva al formulario', await nav.evaluar('document.activeElement.id') == 'movimiento-concepto')
    await nav.evaluar('document.querySelector("#form-movimiento").requestSubmit()')
    await nav.esperar(300)
    comprobar('Movimiento vacío: errores de concepto e importe', await nav.se_ve('#movimiento-error-concepto') and await nav.se_ve('#movimiento-error-importe'))
    await nav.evaluar('(f => { f.elements.concepto.value = "Cine"; f.elements.importe.value = "12.5"; f.elements.categoria.value = "Ocio"; f.requestSubmit(); })(document.querySelector("#form-movimiento"))')
    await nav.esperar(700)
    cine = await nav.evaluar('store.list("gastos").then(l => l.find(g => g.concepto === "Cine"))')
    comprobar('Gasto variable guardado en céntimos con la fecha de hoy', cine and cine['importeCentimos'] == 1250 and cine['fecha'] == await nav.evaluar('obtenerHoy()'), str(cine))
    comprobar('Sale en «Movimientos del mes»', 'Cine' in await nav.texto('[aria-labelledby=titulo-movimientos] .lista-movimientos'))

    await nav.evaluar('(f => { f.elements.tipo.value = "ingreso"; f.elements.tipo.dispatchEvent(new Event("change", { bubbles: true })); })(document.querySelector("#form-movimiento"))')
    await nav.esperar(200)
    comprobar('Tipo ingreso: sin categoría y con día previsto', not await nav.se_ve('#movimiento-categoria') and await nav.se_ve('#movimiento-dia'))
    await nav.evaluar('(f => { f.elements.concepto.value = "Venta"; f.elements.importe.value = "20"; f.elements.diaPrevisto.value = "40"; f.requestSubmit(); })(document.querySelector("#form-movimiento"))')
    await nav.esperar(300)
    comprobar('Día previsto 40: error', await nav.se_ve('#movimiento-error-dia'))
    await nav.evaluar('(f => { f.elements.diaPrevisto.value = "15"; f.elements.cobrado.click(); f.requestSubmit(); })(document.querySelector("#form-movimiento"))')
    await nav.esperar(700)
    venta = await nav.evaluar('store.list("ingresos").then(l => l.find(i => i.concepto === "Venta"))')
    comprobar('Ingreso cobrado: con mes, día previsto y fecha de cobro', venta and venta['mes'] == mes and venta['diaPrevisto'] == 15 and venta['cobrado'] and venta['fecha'] == await nav.evaluar('obtenerHoy()'), str(venta))

    # Editar un movimiento
    clave_cine = f'gastos|{cine["id"]}'
    await nav.pulsar(f'[data-accion="editar-movimiento"][data-movimiento="{clave_cine}"]', 500)
    comprobar('Editar movimiento: foco en el concepto', await nav.evaluar('document.activeElement.name') == 'concepto')
    comprobar('Editar movimiento: el importe sale en formato español', await nav.evaluar('document.querySelector("[data-formulario=editar-movimiento]").elements.importe.value') == '12,50')
    await nav.evaluar('(f => { f.elements.importe.value = "15,00"; f.requestSubmit(); })(document.querySelector("[data-formulario=editar-movimiento]"))')
    await nav.esperar(600)
    comprobar('Editar movimiento: guarda el importe', await nav.evaluar(f'store.get("gastos", "{cine["id"]}").then(g => g.importeCentimos)') == 1500)

    # Casilla «Pagado» de un fijo
    alquiler = await nav.evaluar(f'store.list("gastos").then(l => l.find(g => g.tipo === "fijo" && g.mes === "{mes}" && g.concepto === "Alquiler"))')
    casilla = f'[data-marcar-movimiento="gastos|{alquiler["id"]}"]'
    estaba_pagado = alquiler['pagado']
    await nav.pulsar(casilla, 600)
    despues = await nav.evaluar(f'store.get("gastos", "{alquiler["id"]}")')
    comprobar('Casilla «Pagado» cambia el estado', despues['pagado'] != estaba_pagado)
    if estaba_pagado:
        comprobar('Desmarcar «Pagado»: pasa a «Previsto» y se quita la fecha', 'fecha' not in despues and 'Previsto' in await nav.texto('.cifras-balance'))
        await nav.pulsar(casilla, 600)
    comprobar('Marcar «Pagado»: apunta la fecha de hoy', await nav.evaluar(f'store.get("gastos", "{alquiler["id"]}").then(g => g.fecha)') == await nav.evaluar('obtenerHoy()'))

    # Umbral del 80 %: normal → cerca → pasado
    resumen = await nav.evaluar(resumen_js)
    comprobar('Disponible para variables: estado inicial normal', resumen['estadoDisponible'] == 'normal' and await nav.evaluar('!!document.querySelector(".disponible.estado-normal")'), str(resumen))
    hasta_el_80 = -(-resumen['disponible'] * 8 // 10) - resumen['totalVariables']  # redondeo hacia arriba
    await nav.evaluar(f'crearMovimiento({{ tipo: "variable", concepto: "Compra grande", importeCentimos: {hasta_el_80}, categoria: "Otros", fecha: obtenerHoy() }})')
    await nav.esperar(600)
    comprobar('Al llegar al 80 %: barra naranja y «Cerca del límite»',
              await nav.evaluar('!!document.querySelector(".disponible.estado-cerca")') and 'Cerca del límite' in await nav.texto('.disponible'))
    await nav.evaluar('crearMovimiento({ tipo: "variable", concepto: "Otra compra", importeCentimos: 100000, categoria: "Otros", fecha: obtenerHoy() })')
    await nav.esperar(600)
    resumen = await nav.evaluar(resumen_js)
    pasado = await nav.evaluar(f'formatearImporte({resumen["totalVariables"] - resumen["disponible"]})')
    comprobar('Al pasarse: naranja, icono y «Te has pasado en X €»',
              await nav.evaluar('!!document.querySelector(".disponible.estado-pasado svg")') and f'Te has pasado en {pasado}' in await nav.texto('.disponible'))
    await nav.captura(os.path.join(carpeta, 'hogar-balance.png'))
    for concepto in ['Compra grande', 'Otra compra', 'Cine']:
        await nav.evaluar(f'store.list("gastos").then(l => l.find(g => g.concepto === "{concepto}")).then(g => borrarMovimiento("gastos", g.id))')
    await nav.evaluar(f'borrarMovimiento("ingresos", "{venta["id"]}")')
    await nav.esperar(500)

    # Borrar un fijo que se repite pregunta «Solo este mes / Este mes y los siguientes»
    await nav.pulsar(f'[data-accion="editar-movimiento"][data-movimiento="gastos|{alquiler["id"]}"]', 500)
    comprobar('Editar un fijo con plantilla: casilla «Aplicar también a los meses siguientes» marcada',
              await nav.evaluar('document.querySelector("[data-formulario=editar-movimiento]").elements.aplicarSiguientes.checked') is True)
    await nav.pulsar('[data-accion="borrar-movimiento"]', 300)
    comprobar('Borrar un fijo que se repite: pregunta solo este mes o los siguientes',
              await nav.evaluar('[...document.querySelectorAll("#dialogo-botones button")].map(b => b.textContent).join("|")') == 'Cancelar|Solo este mes|Este mes y los siguientes')
    await nav.pulsar_opcion_dialogo(-1, 300)
    await nav.pulsar('[data-accion="cancelar-editar-movimiento"]', 400)

    # Cambio de mes: el siguiente copia los fijos; el pasado no inventa nada
    fijos_mes = lambda m: f'store.list("gastos").then(l => l.filter(g => g.tipo === "fijo" && g.mes === "{m}").length)'
    plantillas = await nav.evaluar('store.list("gastosFijosPlantilla").then(l => l.length)')
    await nav.pulsar('[data-accion="mes-balance-siguiente"]', 800)
    siguiente = await nav.evaluar('sumarMesesAMes(obtenerMesActual(), 1)')
    comprobar('Mes siguiente: título y fijos copiados sin pagar',
              await nav.evaluar(f'formatearMes("{siguiente}")') in await nav.texto('#titulo-balance + .navegacion-semana')
              and await nav.evaluar(fijos_mes(siguiente)) == plantillas and 'Previsto' in await nav.texto('.cifras-balance'))
    comprobar('Mes siguiente: compara con el actual', f'Comparado con {await nav.evaluar("nombreDelMes(obtenerMesActual())")}' in await nav.texto('#titulo-categorias ~ p') if await nav.evaluar('!!document.querySelector(".fila-categoria")') else True)
    # Dos meses atrás: otras pruebas simulan días de la semana actual, que pueden caer en el mes anterior
    # (y entonces ese mes fue «el actual» y sí se copió)
    for _ in range(3):
        await nav.pulsar('[data-accion="mes-balance-anterior"]', 500)
    await nav.esperar(300)
    anterior = await nav.evaluar('sumarMesesAMes(obtenerMesActual(), -2)')
    detalle = await nav.evaluar(f'store.list("gastos").then(l => JSON.stringify(l.filter(g => g.tipo === "fijo" && g.mes === "{anterior}")))')
    comprobar('Mes pasado: no se copian fijos', await nav.evaluar(fijos_mes(anterior)) == 0, detalle)
    comprobar('Mes sin datos anteriores: «aún sin datos»', 'aún sin datos' in await nav.texto('#titulo-categorias ~ p'))
    await nav.pulsar('[data-accion="mes-balance-actual"]', 500)
    comprobar('«Este mes» vuelve al actual', await nav.evaluar(f'formatearMes("{mes}")') in await nav.texto('#titulo-balance + .navegacion-semana'))
    # Atajo ← / →: cambian de mes con el foco en la tarjeta del balance; en un campo de texto no
    await nav.evaluar('document.querySelector("[data-accion=mes-balance-siguiente]").focus()')
    await pulsar_tecla(nav, 'ArrowRight', 39)
    comprobar('Balance: → pasa al mes siguiente y el foco queda en su flecha',
              await nav.evaluar('obtenerMesBalance()') == await nav.evaluar('sumarMesesAMes(obtenerMesActual(), 1)')
              and await nav.evaluar('document.activeElement.dataset.claveFoco') == 'balance-mes-siguiente')
    await pulsar_tecla(nav, 'ArrowLeft', 37)
    comprobar('Balance: ← vuelve al mes anterior', await nav.evaluar('obtenerMesBalance()') == await nav.evaluar('obtenerMesActual()'))
    await nav.evaluar('document.querySelector("#movimiento-concepto").focus()')
    await pulsar_tecla(nav, 'ArrowRight', 39)
    comprobar('Balance: → en un campo de texto no cambia el mes', await nav.evaluar('obtenerMesBalance()') == await nav.evaluar('obtenerMesActual()'))

    # Aviso «Toca hoy» de los domingos. Desde I-16, un gasto variable de la semana lo quita, y las pruebas de antes han
    # apuntado alguno: se apartan un momento y se devuelven tal cual al terminar
    domingo = await nav.evaluar('calcularSemana(obtenerHoy())[6]')
    lunes = await nav.evaluar('calcularSemana(obtenerHoy())[0]')
    apartados = await apartar_gastos_de_la_semana(nav, domingo)
    await nav.evaluar(f'simularHoy("{domingo}")')
    await nav.esperar(500)
    comprobar('Domingo: aviso «Toca hoy» en Hogar con «Ir al balance»', await nav.se_ve('.aviso-toca-hoy') and await nav.evaluar('!!document.querySelector("[data-accion=ir-al-balance]")'))
    await nav.pulsar('[data-accion="ir-al-balance"]', 300)
    comprobar('«Ir al balance» lleva el foco al balance', await nav.evaluar('document.activeElement.id') == 'titulo-balance')
    await nav.evaluar(f'simularHoy("{lunes}")')
    await nav.esperar(500)
    comprobar('Lunes: sin aviso del domingo', not await nav.evaluar('!!document.querySelector(".aviso-toca-hoy")'))
    await nav.evaluar('simularHoy(null)')
    await devolver_gastos(nav, apartados)
    await nav.esperar(500)

    # Resumen de Hogar en Hoy
    await nav.evaluar('location.hash = "#hoy/semana"')
    await nav.esperar(600)
    comprobar('Hoy: el resumen de Hogar enseña el balance del mes', 'Balance de' in await nav.texto('#titulo-resumen-hogar ~ p') and '€' in await nav.texto('.cifra-resumen'))


async def probar_copia_antigua(nav):
    copia_v1 = {
        'app': 'panel-tareas', 'version': 1, 'creada': '2026-10-20T10:00:00.000Z',
        'colecciones': {
            'ingresos': [{'id': 'x1', 'mes': '2026-10', 'concepto': 'Antiguo', 'importe': 12.34, 'cobrado': True}],
            'gastos': [{'id': 'x2', 'tipo': 'fijo', 'fecha': '2026-10-01', 'concepto': 'Luz vieja', 'importe': 1234.5, 'categoria': 'Suministros', 'pagado': True},
                       {'id': 'x3', 'tipo': 'variable', 'fecha': '2026-10-03', 'concepto': 'Céntimos', 'importe': 0.1, 'categoria': 'Otros', 'pagado': True}],
            'gastosFijosPlantilla': [{'id': 'x4', 'concepto': 'Wifi', 'importe': 39.9, 'categoria': 'Teléfono e internet'}],
            'platos': [{'id': 'pl01', 'nombre': 'Lentejas', 'ingredientes': [], 'retirado': False}],
            'menu': [{'id': '2026-10-05', 'fecha': '2026-10-05', 'comida': 'pl01', 'cena': 'Migas', 'platoNuevo': True}]
        }
    }
    await nav.evaluar('pedirFicheroJSON = async () => (' + json.dumps(copia_v1) + ')')
    await nav.evaluar('importarCopia(); 0')
    await nav.esperar(400)
    await nav.pulsar_opcion_dialogo(0, 1200)
    comprobar('Copia antigua: euros pasan a céntimos',
              await nav.evaluar('store.get("ingresos", "x1").then(i => i.importeCentimos)') == 1234
              and await nav.evaluar('store.get("gastos", "x2").then(g => g.importeCentimos)') == 123450
              and await nav.evaluar('store.get("gastos", "x3").then(g => g.importeCentimos)') == 10
              and await nav.evaluar('store.get("gastosFijosPlantilla", "x4").then(p => p.importeCentimos)') == 3990)
    comprobar('Copia antigua: ya no queda el campo «importe»', await nav.evaluar('store.get("gastos", "x2").then(g => "importe" in g)') is False)
    comprobar('Copia antigua: el fijo pasa a tener mes', await nav.evaluar('store.get("gastos", "x2").then(g => g.mes)') == '2026-10')
    comprobar('Copia antigua: el menú pasa a huecos',
              await nav.evaluar('store.get("menu", "2026-10-05")') == {'id': '2026-10-05', 'fecha': '2026-10-05', 'comida': {'platoId': 'pl01'}, 'cena': {'texto': 'Migas', 'nuevo': True}})
    comprobar('Tras importar, los datos quedan en la versión actual', await nav.evaluar('leerAjustes().then(a => a.versionDatos === VERSION_COPIA)'))

    # Datos antiguos guardados en el navegador: se convierten solos al abrir el panel
    await nav.evaluar('''(() => {
        localStorage.setItem("panel:ingresos", JSON.stringify({ m1: { id: "m1", mes: "2026-11", concepto: "Viejo", importe: 5, cobrado: false } }));
        const ajustes = JSON.parse(localStorage.getItem("panel:ajustes"));
        ajustes.general.versionDatos = 1;
        localStorage.setItem("panel:ajustes", JSON.stringify(ajustes));
        location.reload();
    })()''')
    await nav.esperar(1500)
    comprobar('Datos antiguos del navegador: se convierten al abrir', await nav.evaluar('store.get("ingresos", "m1").then(i => i.importeCentimos)') == 500
              and await nav.evaluar('leerAjustes().then(a => a.versionDatos === VERSION_COPIA)'))


async def probar_fijo_id_determinista(nav):
    """(2) guardarFijoDesdePlantilla es idempotente: id «fijo-<plantilla>-<mes>», ni duplica ni reescribe."""
    plantilla = {'id': 'pl-6a', 'concepto': 'Internet', 'importeCentimos': 3000, 'categoria': 'Vivienda'}
    mes = '2032-05'
    fijos = f'store.list("gastos").then(l => l.filter(g => g.plantillaId === "pl-6a" && g.mes === "{mes}"))'
    await nav.evaluar(f'Promise.all([1, 2, 3].map(() => guardarFijoDesdePlantilla({json.dumps(plantilla)}, "{mes}")))')
    creados = await nav.evaluar(fijos)
    comprobar('Fijo de plantilla: tres llamadas a la vez dan un solo gasto', len(creados) == 1, str(creados))
    comprobar('Fijo de plantilla: id fijo-<plantilla>-<mes>', creados and creados[0]['id'] == f'fijo-pl-6a-{mes}', str(creados))
    await nav.evaluar(f'store.get("gastos", "fijo-pl-6a-{mes}").then(g => store.set("gastos", g.id, {{ ...g, pagado: true, importeCentimos: 3100 }}))')
    await nav.evaluar(f'guardarFijoDesdePlantilla({json.dumps(plantilla)}, "{mes}")')
    otra_vez = await nav.evaluar(fijos)
    comprobar('Fijo de plantilla: si ya existe no se reescribe (se conserva pagado y el importe cambiado)',
              len(otra_vez) == 1 and otra_vez[0]['pagado'] is True and otra_vez[0]['importeCentimos'] == 3100, str(otra_vez))
    await nav.evaluar(f'guardarFijoDesdePlantilla({json.dumps(plantilla)}, "2032-06")')
    comprobar('Fijo de plantilla: otro mes es otro gasto', await nav.evaluar('store.get("gastos", "fijo-pl-6a-2032-06").then(g => !!g)'))
    await nav.evaluar(f'Promise.all(["{mes}", "2032-06"].map(m => store.remove("gastos", "fijo-pl-6a-" + m)))')
    await nav.esperar(400)


async def probar_aviso_semana_sin_gastos(nav, url=URL_PANEL, fecha_simulada=None):
    """Revisión de la versión 21 (I-16): el aviso «Toca hoy» de Hogar deja de pedir el repaso del balance en cuanto hay un
    gasto variable de esta semana o se pulsa «Esta semana no he gastado nada» (guardado en la base compartida, con
    «Deshacer», hasta la semana siguiente). Un fijo o un ingreso no lo quitan. Si quedan platos nuevos por decidir, el
    aviso sigue solo con eso. Dos dispositivos con una base vacía (no le afectan los gastos de otras pruebas). Inventado."""
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [JS_BASE_DOS_DISPOSITIVOS]
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, guiones)
        conexion_b = None
        try:
            ev = lambda expresion, pestana=A: evaluar_o_nada(pestana, expresion)
            # El día de revisión de la semana actual (domingo por defecto) y el de la semana siguiente
            dia = await ev('fechaDelDiaEnSemana(calcularSemana(obtenerHoy()), valorAjuste("diaRevisionHogar"))')
            lunes = await ev(f'calcularSemana("{dia}")[0]')
            dia_siguiente = dia_mas(dia, 7)
            mes = dia[:7]
            pestana_b, conexion_b = await abrir_otra_pestana(navegador_cdp, contexto, url + '#hogar', guiones)
            await esperar_panel_listo(pestana_b, url)
            for pestana in (A, pestana_b):
                await ev(f'window.__latenciaMs = 1; window.__retrasoEventosMs = 5; simularHoy("{dia}"); location.hash = "#hogar"; 0', pestana)
            await A.esperar(800)
            aviso = lambda pestana=A: ev('''(a => a ? { texto: a.innerText, sinGastos: (b => b ? b.getBoundingClientRect().height : 0)(a.querySelector('[data-accion="semana-sin-gastos"]')),
                irAlMenu: !!a.querySelector('[data-accion="ir-al-menu"]') } : null)(document.querySelector(".aviso-toca-hoy"))''', pestana)
            movimiento = lambda datos: ev(f'crearMovimiento({json.dumps(datos, ensure_ascii=False)}, "{dia}").then(m => m.id)')

            # Un fijo pagado, un ingreso cobrado y un gasto variable de la semana pasada no lo quitan
            await movimiento({'tipo': 'fijo', 'mes': mes, 'concepto': 'Fijo inventado', 'importeCentimos': 1000, 'categoria': 'Vivienda', 'marcado': True})
            await movimiento({'tipo': 'ingreso', 'mes': mes, 'concepto': 'Ingreso inventado', 'importeCentimos': 5000, 'marcado': True})
            await movimiento({'tipo': 'variable', 'concepto': 'Gasto inventado viejo', 'importeCentimos': 700, 'categoria': 'Ocio', 'fecha': dia_mas(lunes, -1)})
            await A.esperar(500)
            inicial = await aviso() or {}
            comprobar('Toca hoy (Hogar): un fijo, un ingreso o un gasto de la semana pasada no lo quitan; ofrece «Esta semana no he gastado nada» (44 px)',
                      'toca repasar el balance' in inicial.get('texto', '') and inicial.get('sinGastos', 0) >= 44, str(inicial))

            # Un gasto variable de esta semana lo quita; si se borra, vuelve
            gasto = await movimiento({'tipo': 'variable', 'concepto': 'Gasto inventado', 'importeCentimos': 1250, 'categoria': 'Ocio', 'fecha': lunes})
            await A.esperar(500)
            con_gasto = await aviso()
            await ev(f'store.remove("gastos", "{gasto}")')
            await A.esperar(500)
            sin_gasto = await aviso() or {}
            comprobar('Toca hoy (Hogar): un gasto variable de esta semana lo quita; si se borra, vuelve con el botón',
                      gasto is not None and con_gasto is None and sin_gasto.get('sinGastos', 0) >= 44, f'{con_gasto} | {sin_gasto}')

            # «Esta semana no he gastado nada»: lo quita en los dos dispositivos, se guarda en la base y el foco va al título
            await ev('document.querySelector(\'[data-accion="semana-sin-gastos"]\').focus(); document.querySelector(\'[data-accion="semana-sin-gastos"]\').click(); 0')
            await A.esperar(700)
            guardado = await ev('store.get("ajustes", "general").then(a => a && a.semanaSinGastosHogar)')
            foco = await ev('document.activeElement.dataset.claveFoco || document.activeElement.tagName')
            notificacion = await ev('document.querySelector("#notificacion-texto").textContent') or ''
            comprobar('Toca hoy (Hogar): «Esta semana no he gastado nada» lo quita, lo guarda en la base compartida (el lunes) con «Deshacer» y el foco va al título',
                      await aviso() is None and guardado == lunes and foco == 'titulo-hogar' and 'no has gastado nada' in notificacion
                      and await ev('document.querySelector("#notificacion-accion")?.textContent') == 'Deshacer', f'{guardado} {foco} {notificacion}')
            await esperar_hasta(pestana_b, '!document.querySelector(".aviso-toca-hoy")', 5000)
            comprobar('Toca hoy (Hogar): el otro dispositivo también deja de verlo',
                      guardado == lunes and await aviso(pestana_b) is None, str(await aviso(pestana_b)))

            # La semana siguiente vuelve a salir; al volver a esta, sigue quitado
            await ev(f'simularHoy("{dia_siguiente}"); 0')
            await A.esperar(600)
            siguiente = await aviso() or {}
            await ev(f'simularHoy("{dia}"); 0')
            await A.esperar(600)
            comprobar('Toca hoy (Hogar): la semana siguiente vuelve a salir, con el botón; esta semana sigue quitado',
                      siguiente.get('sinGastos', 0) >= 44 and await aviso() is None, str(siguiente))

            # «Deshacer» lo devuelve (también en el otro dispositivo)
            await ev('document.querySelector("#notificacion-accion").click(); 0')
            await A.esperar(700)
            deshecho = await aviso() or {}
            await esperar_hasta(pestana_b, '!!document.querySelector(".aviso-toca-hoy")', 5000)
            comprobar('Toca hoy (Hogar): «Deshacer» lo devuelve en los dos dispositivos',
                      deshecho.get('sinGastos', 0) >= 44 and (await aviso(pestana_b) or {}).get('sinGastos', 0) >= 44
                      and not await ev('store.get("ajustes", "general").then(a => a && a.semanaSinGastosHogar)'), str(deshecho))

            # Con un plato nuevo por decidir, el aviso sigue solo con eso, y el foco va a «Ir al menú», que lleva al menú
            await ev(f'store.set("menu", "{lunes}", {{ id: "{lunes}", fecha: "{lunes}", comida: {{ texto: "Plato inventado", nuevo: true }} }})')
            await A.esperar(500)
            await ev('document.querySelector(\'[data-accion="semana-sin-gastos"]\').focus(); document.querySelector(\'[data-accion="semana-sin-gastos"]\').click(); 0')
            await A.esperar(700)
            platos = await aviso() or {}
            foco = await ev('document.activeElement.dataset.claveFoco || ""')
            await ev('document.querySelector(\'[data-accion="ir-al-menu"]\')?.click(); 0')
            await A.esperar(300)
            errores = errores_canvas(A) + errores_canvas(pestana_b)
            comprobar('Toca hoy (Hogar): si quedan platos nuevos por decidir, el aviso sigue solo con eso; el foco va a «Ir al menú», que lleva al menú (sin errores en los dos dispositivos)',
                      'toca decidir los platos nuevos' in platos.get('texto', '') and 'balance' not in platos.get('texto', '')
                      and not platos.get('sinGastos') and platos.get('irAlMenu') and foco == 'ir-al-menu'
                      and await ev('document.activeElement.id') == 'titulo-menu' and not errores, f'{platos} {foco} {errores}')
        finally:
            if conexion_b:
                await conexion_b.close()
            await conexion_a.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


# ---------------------------------------------------------------------------
# Etapa 7d: subpestañas de Hogar
# ---------------------------------------------------------------------------

CLAVE_SUBPESTANA_HOGAR = 'panel-dispositivo:subpestana:hogar'
# Un título de cada bloque, por subpestaña: sirve para ver que están en la suya y no en las otras
BLOQUES_POR_SUBPESTANA_HOGAR = {
    'tareas': ['#titulo-tareas-hogar'],
    'menu': ['#titulo-menu', '#titulo-compra'],
    'platos': ['#titulo-platos'],   # «Platos retirados» solo sale si hay retirados
    'balance': ['#titulo-balance', '#titulo-categorias', '#titulo-movimientos'],
}


async def subpestana_abierta_hogar(nav):
    return await nav.evaluar('document.querySelector("#contenido [role=tab][aria-selected=true]").dataset.subpestana')


async def probar_subpestanas_hogar(nav):
    """Etapa 7d: Hogar se reparte en Tareas, Menú y compra, Platos y Balance; cada bloque está solo en la suya, #hogar abre
    la recordada (o Tareas), el aviso de la revisión sale arriba en las cuatro, y los botones que cruzan de una a otra
    (Añadir movimiento, Ir al balance, Ir al menú) llegan con el foco en su sitio."""
    await nav.evaluar(f'localStorage.removeItem("{CLAVE_SUBPESTANA_HOGAR}"); location.hash = "#hogar"; 0')
    await nav.esperar(600)
    titulos = await nav.evaluar('[...document.querySelectorAll("#contenido [role=tab][data-subpestana]")].map(b => [b.dataset.subpestana, b.firstChild.textContent.trim()])')
    comprobar('Hogar: cuatro subpestañas, Tareas, Menú y compra, Platos y Balance',
              titulos == [['tareas', 'Tareas'], ['menu', 'Menú y compra'], ['platos', 'Platos'], ['balance', 'Balance']], str(titulos))
    comprobar('Hogar: #hogar, sin nada recordado, abre «Tareas»', await subpestana_abierta_hogar(nav) == 'tareas')

    # Cada subpestaña tiene sus bloques y ninguno de las otras
    for abierta, propios in BLOQUES_POR_SUBPESTANA_HOGAR.items():
        await abrir_subpestana_hogar(nav, abierta)
        ajenos = [bloque for otra, bloques in BLOQUES_POR_SUBPESTANA_HOGAR.items() if otra != abierta for bloque in bloques]
        presentes = await nav.evaluar(f'{json.dumps(propios)}.every(b => !!document.querySelector("#panel-subpestana " + b))')
        intrusos = await nav.evaluar(f'{json.dumps(ajenos)}.filter(b => !!document.querySelector(b))')
        comprobar(f'Hogar › {abierta}: sus bloques están y los de las otras subpestañas no', presentes and intrusos == [], str(intrusos))

    # Lo que se cambia en una subpestaña no se pierde al repintar (cambiar de subpestaña y volver)
    await abrir_subpestana_hogar(nav, 'menu')
    semana_actual = await nav.evaluar('obtenerSemanaMenu()[0]')
    await nav.pulsar('[data-accion="semana-siguiente"]', 500)
    semana_elegida = await nav.evaluar('obtenerSemanaMenu()[0]')
    await abrir_subpestana_hogar(nav, 'platos')
    await abrir_subpestana_hogar(nav, 'menu')
    comprobar('Hogar › menú: la semana elegida sigue al volver a la subpestaña',
              semana_elegida != semana_actual and await nav.evaluar('obtenerSemanaMenu()[0]') == semana_elegida)
    await nav.pulsar('[data-accion="semana-actual"]', 500)

    # #hogar abre la recordada
    await abrir_subpestana_hogar(nav, 'platos')
    comprobar('Hogar: la subpestaña elegida se guarda en este dispositivo', await nav.evaluar(f'localStorage.getItem("{CLAVE_SUBPESTANA_HOGAR}")') == 'platos')
    await nav.evaluar('location.hash = "#estudios"; 0')
    await nav.esperar(500)
    await nav.evaluar('location.hash = "#hogar"; 0')
    await nav.esperar(600)
    comprobar('Hogar: #hogar abre la subpestaña recordada (Platos)', await subpestana_abierta_hogar(nav) == 'platos' and await nav.se_ve('#titulo-platos'))

    # «Añadir movimiento» (cabecera) desde Tareas: llega a Balance con el foco en el concepto
    await abrir_subpestana_hogar(nav, 'tareas')
    await nav.pulsar('[data-accion="ir-a-movimiento"]', 700)
    comprobar('Hogar: «Añadir movimiento» desde Tareas abre Balance con el foco en el concepto',
              await subpestana_abierta_hogar(nav) == 'balance' and await nav.evaluar('document.activeElement.id') == 'movimiento-concepto')
    await nav.pulsar('[data-accion="ir-a-movimiento"]', 300)
    comprobar('Hogar: «Añadir movimiento» estando ya en Balance solo lleva el foco', await nav.evaluar('document.activeElement.id') == 'movimiento-concepto')

    # El aviso de la revisión sale arriba en las cuatro; «Ir al balance» e «Ir al menú» llevan a su subpestaña
    domingo = await nav.evaluar('calcularSemana(obtenerHoy())[6]')
    lunes = await nav.evaluar('calcularSemana(obtenerHoy())[0]')
    apartados = await apartar_gastos_de_la_semana(nav, domingo)
    await nav.evaluar(f'simularHoy("{domingo}")')
    for abierta in BLOQUES_POR_SUBPESTANA_HOGAR:
        await abrir_subpestana_hogar(nav, abierta, 600)
        arriba = await nav.evaluar('(() => { const aviso = document.querySelector(".aviso-toca-hoy"); const panel = document.querySelector("#panel-subpestana");'
                                   ' return !!aviso && panel.firstElementChild === aviso; })()')
        comprobar(f'Hogar › {abierta}: el aviso «Toca hoy» sale arriba', arriba)
    await abrir_subpestana_hogar(nav, 'tareas', 600)
    await nav.pulsar('[data-accion="ir-al-balance"]', 700)
    comprobar('Hogar: «Ir al balance» desde Tareas llega a Balance con el foco en su título',
              await subpestana_abierta_hogar(nav) == 'balance' and await nav.evaluar('document.activeElement.id') == 'titulo-balance')
    # «Ir al menú» solo sale con el balance repasado y un plato nuevo por decidir: se prepara y se deja como estaba
    previo = await nav.evaluar(f'store.get("menu", "{lunes}")')
    anterior = await nav.evaluar('apuntarSemanaSinGastos(obtenerHoy())')
    await nav.evaluar(f'store.set("menu", "{lunes}", {{ id: "{lunes}", fecha: "{lunes}", comida: {{ texto: "Plato inventado", nuevo: true }}, cena: null }})')
    await abrir_subpestana_hogar(nav, 'tareas', 700)
    await nav.pulsar('[data-accion="ir-al-menu"]', 700)
    comprobar('Hogar: «Ir al menú» desde Tareas llega a «Menú y compra» con el foco en el título del menú',
              await subpestana_abierta_hogar(nav) == 'menu' and await nav.evaluar('document.activeElement.id') == 'titulo-menu')
    await nav.evaluar(f'deshacerSemanaSinGastos({json.dumps(anterior)})')
    if previo:
        await nav.evaluar(f'store.set("menu", "{lunes}", {json.dumps(previo)})')
    else:
        await nav.evaluar(f'store.remove("menu", "{lunes}")')
    await nav.evaluar('simularHoy(null); 0')
    await devolver_gastos(nav, apartados)
    await abrir_subpestana_hogar(nav, 'tareas')


async def probar_avisos_de_subpestanas_hogar(nav):
    """Contador de Hogar › Tareas: las pendientes del hogar con fecha pasada; ni las de hoy, ni las hechas, ni las de otra categoría."""
    hoy = '2026-11-04'
    tareas = [tarea('a', '2026-11-03', categoria='hogar'), tarea('b', hoy, categoria='hogar'), tarea('c', '2026-11-01', True, categoria='hogar'),
              tarea('d', '2026-11-01', categoria='estudios')]
    cuentas = await nav.evaluar(f'contarAvisosDeSubpestanas("hogar", {json.dumps({"tasks": tareas})}, "{hoy}")')
    comprobar('Avisos de Hogar: Tareas = 1 vencida; el resto sin contador', cuentas == {'tareas': 1, 'menu': 0, 'platos': 0, 'balance': 0}, str(cuentas))
