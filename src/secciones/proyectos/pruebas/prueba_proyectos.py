"""Pruebas de la sección Proyectos (Etapa 7b). Solo usan las ayudas comunes (pruebas/ayudas.py), nunca las
de otra sección. Se lanzan desde pruebas/prueba_navegador.py, en su orden."""
from ayudas import *  # comprobar, Navegador, constantes y ayudas comunes

ALTO_MAXIMO_BOTON_FILA = 48  # Un botón mide 44 px; estirado por el texto de al lado mediría mucho más


async def abrir_subpestana_proyectos(nav, subpestana, espera=500):
    """Proyectos se reparte en subpestañas (tablero, seguimiento): antes de mirar un bloque se abre la suya."""
    await nav.evaluar(f'location.hash = "#proyectos/{subpestana}"; 0')
    await nav.esperar(espera)


# ---------------------------------------------------------------------------
# Etapa 4a: Proyectos (tablero, vista, pasos, diario y .md)
# ---------------------------------------------------------------------------

async def crear_proyecto_de_prueba(nav, nombre, creado, pasos):
    """Crea un proyecto con sus pasos [(texto, hecho, fecha)] y devuelve su id (los pasos se crean el día «creado»)."""
    proyecto = await nav.evaluar(f'crearProyecto({{ nombre: {json.dumps(nombre)} }}, "{creado}")')
    for texto, hecho, fecha in pasos:
        await nav.evaluar(f'anadirPaso("{proyecto["id"]}", {{ texto: {json.dumps(texto)}, hecho: {json.dumps(hecho)}, fecha: {json.dumps(fecha)} }}, "{creado}")')
    return proyecto['id']


async def pulsar_si_existe(nav, selector, espera=300):
    """Pulsa el elemento si está (sin parar la prueba si no está: con el código anterior puede no salir)."""
    await nav.evaluar(f'document.querySelector({json.dumps(selector)})?.click(); 0')
    await nav.esperar(espera)


def js_pasos(proyecto_id):
    return f'store.list("pasos").then(l => pasosDelProyecto(l, "{proyecto_id}"))'


async def probar_tablero_proyectos(nav):
    await abrir_subpestana_proyectos(nav, 'tablero', 700)
    comprobar('Tablero: los 4 proyectos del ejemplo en «En curso»', await nav.evaluar('document.querySelectorAll("[aria-labelledby=columna-en-curso] .tarjeta-proyecto").length') == 4)
    revista = await nav.evaluar('[...document.querySelectorAll(".tarjeta-proyecto")].find(t => t.textContent.includes("Revista")).textContent')
    comprobar('Tarjeta del Revista: avance, siguiente paso y vínculo con Estudios',
              '3 de 6 pasos · 50 %' in revista and 'Siguiente: Revisión y entrega' in revista and 'Estudios: Trabajo Evaluable (Revista)' in revista, ' '.join(revista.split()))
    comprobar('Columnas vacías con su texto', 'Ningún proyecto en pausa' in await nav.texto('main') and 'Aún no has terminado ningún proyecto' in await nav.texto('main'))
    await abrir_subpestana_proyectos(nav, 'seguimiento')   # El hueco de GitHub está en Seguimiento
    texto_tablero = await nav.texto('main')
    comprobar('«Publicar en GitHub»: hueco de la Etapa 10 (ya no «Etapa 8»)', 'Llega en la Etapa 10' in texto_tablero and 'Etapa 8' not in texto_tablero)
    await abrir_subpestana_proyectos(nav, 'tablero')

    # Nuevo proyecto (sin pasos: avance 0 %, sin NaN)
    await nav.pulsar('[data-accion="nuevo-proyecto"]', 400)
    comprobar('«Nuevo proyecto» abre el formulario con el foco en el nombre', await nav.evaluar('document.activeElement.id') == 'proyecto-nombre')
    await nav.evaluar('document.querySelector("#form-nuevo-proyecto").requestSubmit()')
    await nav.esperar(200)
    comprobar('Nuevo proyecto sin nombre: error', await nav.se_ve('#proyecto-error-nombre'))
    await nav.evaluar('(f => { f.elements.titulo.value = "Proyecto vacío"; f.requestSubmit(); })(document.querySelector("#form-nuevo-proyecto"))')
    await nav.esperar(800)
    comprobar('Crear un proyecto abre su vista', await nav.texto('h1') == 'Proyecto vacío' and (await nav.evaluar('location.hash')).startswith('#proyectos/'))
    comprobar('Proyecto sin pasos: «Sin pasos todavía» y 0 %, sin NaN',
              'Sin pasos todavía' in await nav.texto('.avance-proyecto') and 'NaN' not in await nav.texto('main')
              and await nav.evaluar('document.querySelector(".barra-avance").getAttribute("aria-valuenow")') == '0')
    await abrir_subpestana_proyectos(nav, 'tablero', 600)
    comprobar('Tablero: la tarjeta del proyecto vacío tampoco da NaN', 'NaN' not in await nav.texto('main') and 'Proyecto vacío' in await nav.texto('[aria-labelledby=columna-en-curso]'))


async def probar_logica_proyectos(nav):
    comprobar('Avance sin pasos: 0 de 0, 0 % (sin dividir entre cero)', await nav.evaluar('calcularAvance([])') == {'hechos': 0, 'total': 0, 'porcentaje': 0})
    comprobar('Avance con todos los pasos descartados: 0 %', await nav.evaluar('calcularAvance([{ hecho: true, descartado: true }])') == {'hechos': 0, 'total': 0, 'porcentaje': 0})
    comprobar('Avance: los descartados no cuentan', (await nav.evaluar('calcularAvance([{ hecho: true }, { hecho: true }, { hecho: false }, { hecho: true, descartado: true }])'))['porcentaje'] == 67)

    proyecto = await crear_proyecto_de_prueba(nav, 'Prueba de pasos', '2026-10-20', [('A', False, None), ('B', False, '2026-11-10'), ('C', False, None)])
    pasos = await nav.evaluar(js_pasos(proyecto))
    comprobar('Pasos creados el día del proyecto: sin «Añadido el»', not any('añadidoEl' in paso for paso in pasos))
    tarde = await nav.evaluar(f'anadirPaso("{proyecto}", {{ texto: "D" }}, "2026-10-25")')
    comprobar('Paso añadido otro día: «Añadido el»', tarde['añadidoEl'] == '2026-10-25' and tarde['orden'] == 4)

    # Descartar y restaurar: conserva su fecha y su orden aunque se reordene entre medias
    b = next(paso for paso in pasos if paso['texto'] == 'B')
    await nav.evaluar(f'descartarPaso("{b["id"]}", "Ya no hace falta", "2026-10-26")')
    descartado = await nav.evaluar(f'store.get("pasos", "{b["id"]}")')
    comprobar('Descartar: con fecha y motivo, sin contar en el avance',
              descartado['descartado'] and descartado['descartadoEl'] == '2026-10-26' and descartado['motivo'] == 'Ya no hace falta'
              and await nav.evaluar(f'{js_pasos(proyecto)}.then(p => calcularAvance(p).total)') == 3)
    c = next(paso for paso in pasos if paso['texto'] == 'C')
    await nav.evaluar(f'reordenarPaso("{c["id"]}", 0)')
    orden = await nav.evaluar(f'{js_pasos(proyecto)}.then(p => pasosVigentes(p).map(x => x.texto).join())')
    comprobar('Reordenar: C pasa a ser el primero', orden == 'C,A,D', orden)
    await nav.evaluar(f'restaurarPaso("{b["id"]}")')
    restaurado = await nav.evaluar(f'store.get("pasos", "{b["id"]}")')
    comprobar('Restaurar: conserva su fecha y su orden', restaurado['fecha'] == '2026-11-10' and restaurado['orden'] == b['orden']
              and 'motivo' not in restaurado and not restaurado['descartado'])
    orden = await nav.evaluar(f'{js_pasos(proyecto)}.then(p => pasosVigentes(p).map(x => x.texto).join())')
    comprobar('Restaurar: vuelve a su sitio en la hoja de ruta', orden == 'C,B,A,D', orden)
    comprobar('Reordenar fuera de los límites no rompe nada', await nav.evaluar(f'reordenarPaso("{c["id"]}", 99).then(() => {js_pasos(proyecto)}).then(p => pasosVigentes(p).map(x => x.texto).join())') == 'B,A,D,C')


async def probar_markdown_proyectos(nav):
    # Ida y vuelta: generar ROADMAP.md y leerlo da los mismos pasos (también con paréntesis en el texto)
    proyecto = await crear_proyecto_de_prueba(nav, 'Ida y vuelta', '2026-10-20', [('Trabajo Evaluable (Revista)', True, '2026-11-06'), ('Revisar (otra vez)', False, None)])
    texto = await nav.evaluar(f'Promise.all([store.get("proyectos", "{proyecto}"), {js_pasos(proyecto)}]).then(([p, pasos]) => generarRoadmap(p, pasos))')
    comprobar('ROADMAP.md: formato de casillas y fechas', '- [x] Trabajo Evaluable (Revista) (para el 2026-11-06) (hecho el 2026-10-20)' in texto and '- [ ] Revisar (otra vez)' in texto, texto)
    leidos = await nav.evaluar(f'leerRoadmap({json.dumps(texto)})')
    comprobar('ROADMAP.md: leer lo generado da los mismos pasos',
              [p['texto'] for p in leidos] == ['Trabajo Evaluable (Revista)', 'Revisar (otra vez)'] and leidos[0]['hecho'] and leidos[0]['fecha'] == '2026-11-06', str(leidos))

    # Caso 1: dos pasos con el mismo texto no se confunden ni se pierden
    repetidos = await crear_proyecto_de_prueba(nav, 'Repetidos', '2026-10-20', [('Repasar', False, None), ('Leer', False, None), ('Repasar', True, None)])
    originales = await nav.evaluar(js_pasos(repetidos))
    fichero = '- [x] Repasar\n- [ ] Leer\n- [ ] Repasar\n- [ ] Repasar\n'
    comparacion = await nav.evaluar(f'{js_pasos(repetidos)}.then(p => compararRoadmap(pasosVigentes(p), leerRoadmap({json.dumps(fichero)})))')
    comprobar('Textos repetidos: se emparejan por orden (2 cambios, 1 nuevo, ninguno «ya no está»)',
              len(comparacion['cambios']) == 2 and len(comparacion['nuevos']) == 1 and len(comparacion['yaNoEstan']) == 0, str(comparacion))
    comprobar('Textos repetidos: el 1.º pasa a hecho y el 2.º a pendiente',
              [(c['paso']['id'], c['hecho']) for c in comparacion['cambios']] == [(originales[0]['id'], True), (originales[2]['id'], False)])
    await nav.evaluar(f'{js_pasos(repetidos)}.then(p => aplicarImportacionRoadmap("{repetidos}", compararRoadmap(pasosVigentes(p), leerRoadmap({json.dumps(fichero)})), "2026-10-27"))')
    despues = await nav.evaluar(js_pasos(repetidos))
    comprobar('Textos repetidos: ninguno se pierde y quedan 3 «Repasar»',
              all(any(p['id'] == o['id'] and not p['descartado'] for p in despues) for o in originales)
              and sum(1 for p in despues if p['texto'] == 'Repasar' and not p['descartado']) == 3)
    comprobar('Textos repetidos: cada uno con su estado',
              [p['hecho'] for p in despues if p['texto'] == 'Repasar'] == [True, False, False])

    # Caso 2: un paso con el texto editado fuera = «ya no está» + uno nuevo
    editado = await crear_proyecto_de_prueba(nav, 'Editado fuera', '2026-10-20', [('Revisión y entrega', False, '2026-11-06'), ('Estilos', False, None)])
    fichero = '# Hoja de ruta\n\n- [ ] Revisión y entrega final (para el 2026-11-06)\n- [x] Estilos (hecho el 2026-10-27)\n'
    comparacion = await nav.evaluar(f'{js_pasos(editado)}.then(p => compararRoadmap(pasosVigentes(p), leerRoadmap({json.dumps(fichero)})))')
    comprobar('Texto editado fuera: 1 «ya no está» y 1 nuevo',
              [p['texto'] for p in comparacion['yaNoEstan']] == ['Revisión y entrega'] and [p['texto'] for p in comparacion['nuevos']] == ['Revisión y entrega final'])
    await nav.evaluar('location.hash = "#proyectos/' + editado + '"')
    await nav.esperar(600)
    await nav.evaluar(f'importarRoadmapDesdeTexto("{editado}", {json.dumps(fichero)}); 0')
    await nav.esperar(400)
    secciones = await nav.evaluar('[...document.querySelectorAll("#dialogo-detalle h3")].map(h => h.textContent)')
    comprobar('Importar: diálogo con las tres listas antes de aplicar nada', secciones == ['Nuevos (1)', 'Cambios de estado (1)', 'Ya no están (1)'], str(secciones))
    await nav.pulsar_opcion_dialogo(-1, 500)
    comprobar('Importar y cancelar: no cambia nada', len(await nav.evaluar(js_pasos(editado))) == 2)
    await nav.evaluar(f'importarRoadmapDesdeTexto("{editado}", {json.dumps(fichero)}); 0')
    await nav.esperar(400)
    await nav.pulsar_opcion_dialogo(0, 800)
    despues = await nav.evaluar(js_pasos(editado))
    viejo = next(p for p in despues if p['texto'] == 'Revisión y entrega')
    nuevo = next(p for p in despues if p['texto'] == 'Revisión y entrega final')
    comprobar('Texto editado fuera: el viejo se descarta con «Quitado del ROADMAP.md» (no se borra)',
              viejo['descartado'] and viejo['motivo'] == 'Quitado del ROADMAP.md')
    comprobar('Texto editado fuera: el nuevo entra con su fecha y «Añadido el»', nuevo['fecha'] == '2026-11-06' and 'añadidoEl' in nuevo)
    comprobar('Importar: cambio de estado aplicado con su fecha', next(p for p in despues if p['texto'] == 'Estilos')['fechaHecho'] == '2026-10-27')

    # DIARIO.md: ida y vuelta e importar solo lo nuevo
    await nav.evaluar(f'anadirEntradaDiario("{editado}", "Primera entrada", "2026-10-21")')
    texto_diario = await nav.evaluar(f'Promise.all([store.get("proyectos", "{editado}"), store.list("diario")]).then(([p, d]) => generarDiario(p, entradasDelDiario(d, "{editado}")))')
    comprobar('DIARIO.md: formato con «## fecha»', '## 2026-10-21\n\nPrimera entrada' in texto_diario)
    fichero_diario = texto_diario + '## 2026-10-28\n\nSegunda entrada,\nen dos líneas.\n'
    await nav.evaluar(f'importarDiarioDesdeTexto("{editado}", {json.dumps(fichero_diario)}); 0')
    await nav.esperar(400)
    comprobar('Importar DIARIO.md: solo propone la entrada nueva', await nav.evaluar('[...document.querySelectorAll("#dialogo-detalle li")].length') == 1)
    await nav.pulsar_opcion_dialogo(0, 600)
    entradas = await nav.evaluar(f'store.list("diario").then(d => entradasDelDiario(d, "{editado}").map(e => e.texto))')
    comprobar('Importar DIARIO.md: no duplica y respeta los saltos de línea', entradas == ['Segunda entrada,\nen dos líneas.', 'Primera entrada'], str(entradas))


async def probar_vista_proyecto(nav):
    proyecto = await crear_proyecto_de_prueba(nav, 'Vista de prueba', await nav.evaluar('obtenerHoy()'), [])
    await nav.evaluar(f'location.hash = "#proyectos/{proyecto}"')
    await nav.esperar(600)
    hoy = await nav.evaluar('obtenerHoy()')

    # Añadir pasos
    await nav.evaluar('document.querySelector("#form-nuevo-paso").requestSubmit()')
    await nav.esperar(200)
    comprobar('Nuevo paso vacío: error', await nav.se_ve('#nuevo-paso-error'))
    await nav.evaluar('(f => { f.elements.texto.value = "Primer paso"; f.elements.conFecha.click(); f.requestSubmit(); })(document.querySelector("#form-nuevo-paso"))')
    await nav.esperar(500)
    await nav.evaluar('(f => { f.elements.texto.value = "Segundo paso"; f.requestSubmit(); })(document.querySelector("#form-nuevo-paso"))')
    await nav.esperar(500)
    pasos = await nav.evaluar(js_pasos(proyecto))
    comprobar('Añadir pasos: el primero con fecha de hoy y el foco vuelve al campo',
              [p['texto'] for p in pasos] == ['Primer paso', 'Segundo paso'] and pasos[0]['fecha'] == hoy
              and await nav.evaluar('document.activeElement.id') == 'nuevo-paso-texto')
    comprobar('Subir del primero desactivado (aria-disabled)', await nav.evaluar(f'document.querySelector(\'[data-accion="subir-paso"][data-paso="{pasos[0]["id"]}"]\').getAttribute("aria-disabled")') == 'true')

    # Bajar: cambia el orden y el foco sigue en el botón del paso movido
    await nav.pulsar(f'[data-accion="bajar-paso"][data-paso="{pasos[0]["id"]}"]', 600)
    orden = await nav.evaluar(f'{js_pasos(proyecto)}.then(p => p.map(x => x.texto).join())')
    comprobar('«Bajar» mueve el paso', orden == 'Segundo paso,Primer paso', orden)
    comprobar('«Bajar»: el foco sigue en el botón del paso movido', await nav.evaluar('document.activeElement.dataset.claveFoco') == f'bajar-paso-{pasos[0]["id"]}')

    # Marcar un paso propone una línea para el diario
    await nav.pulsar(f'[data-paso-marcar="{pasos[0]["id"]}"]', 600)
    comprobar('Marcar un paso: queda hecho y propone una línea para el diario',
              await nav.evaluar(f'store.get("pasos", "{pasos[0]["id"]}").then(p => p.hecho)') is True
              and await nav.evaluar('document.activeElement.id') == 'linea-diario'
              and await nav.evaluar('document.querySelector("#linea-diario").value') == 'Hecho: Primer paso.')
    await nav.evaluar('document.querySelector("[data-formulario=propuesta-diario]").requestSubmit()')
    await nav.esperar(500)
    comprobar('«Añadir al diario»: entrada guardada y actividad de hoy',
              await nav.evaluar(f'store.list("diario").then(d => entradasDelDiario(d, "{proyecto}")[0].texto)') == 'Hecho: Primer paso.'
              and await nav.evaluar(f'store.get("proyectos", "{proyecto}").then(p => p.ultimaActividad)') == hoy)
    comprobar('Avance en la vista: 1 de 2 · 50 %', '1 de 2 pasos · 50 %' in await nav.texto('.avance-proyecto'))

    # Editar, descartar con motivo y restaurar
    await nav.pulsar(f'[data-accion="editar-paso"][data-paso="{pasos[1]["id"]}"]', 400)
    await nav.evaluar('(f => { f.elements.texto.value = "Segundo paso, editado"; f.requestSubmit(); })(document.querySelector("[data-formulario=editar-paso]"))')
    await nav.esperar(500)
    comprobar('Editar un paso', await nav.evaluar(f'store.get("pasos", "{pasos[1]["id"]}").then(p => p.texto)') == 'Segundo paso, editado')
    await nav.pulsar(f'[data-accion="descartar-paso"][data-paso="{pasos[1]["id"]}"]', 400)
    comprobar('Descartar: pide el motivo con el foco en él', await nav.evaluar('document.activeElement.name') == 'motivo')
    await nav.evaluar('(f => { f.elements.motivo.value = "No hace falta"; f.requestSubmit(); })(document.querySelector("[data-formulario=descartar-paso]"))')
    await nav.esperar(500)
    comprobar('Descartado: sale en «Pasos descartados» con su motivo', '«No hace falta»' in await nav.texto('.pasos-descartados')
              and '1 de 1 paso · 100 %' in await nav.texto('.avance-proyecto'))
    await nav.pulsar(f'[data-accion="restaurar-paso"][data-paso="{pasos[1]["id"]}"]', 500)
    comprobar('Restaurar desde la vista', not await nav.evaluar('!!document.querySelector(".pasos-descartados")')
              and await nav.evaluar(f'{js_pasos(proyecto)}.then(p => p.map(x => x.texto).join())') == 'Segundo paso, editado,Primer paso')

    # Enlaces
    await nav.evaluar('(f => { f.elements.repositorio.value = "javascript:alert(1)"; f.requestSubmit(); })(document.querySelector("#form-enlaces-proyecto"))')
    await nav.esperar(300)
    comprobar('Enlaces del proyecto: rechaza «javascript:»', await nav.evaluar('document.querySelector("#enlace-proyecto-repositorio").getAttribute("aria-invalid")') == 'true')
    await nav.evaluar('(f => { f.elements.repositorio.value = "https://github.com/ejemplo/repo"; f.requestSubmit(); })(document.querySelector("#form-enlaces-proyecto"))')
    await nav.esperar(500)
    comprobar('Enlaces del proyecto: guarda y enseña la dirección', await nav.evaluar(f'store.get("proyectos", "{proyecto}").then(p => p.enlaces.repositorio)') == 'https://github.com/ejemplo/repo'
              and await nav.evaluar('!!document.querySelector(".enlace-proyecto")'))

    # Vínculo con Estudios
    # t04 «Test Tema 2.1 Final» sigue pendiente (t03 ya se marcó hecha en las pruebas de Hoy)
    await nav.evaluar(js_elegir_en_desplegable('#vinculo-estudios', 't04'))
    await nav.esperar(500)
    comprobar('Vincular con una tarea de Estudios: cuenta atrás', await nav.evaluar(f'store.get("proyectos", "{proyecto}").then(p => p.tareaEstudiosId)') == 't04'
              and 'Estudios: Test Tema 2.1 Final' in await nav.texto('main') and ' · en ' in await nav.texto('main'))

    # Exportar y terminar: paquete final
    await nav.evaluar('window.descargasDePrueba = []; descargarFichero = (nombre, contenido) => window.descargasDePrueba.push({ nombre, contenido }); 0')
    await nav.pulsar('[data-accion="exportar-roadmap"]', 400)
    descargas = await nav.evaluar('window.descargasDePrueba')
    comprobar('Exportar ROADMAP.md', descargas and descargas[0]['nombre'] == 'ROADMAP.md' and '- [x] Primer paso' in descargas[0]['contenido'])
    await nav.evaluar('window.descargasDePrueba = []; 0')
    await nav.evaluar(js_elegir_en_desplegable('#estado-proyecto', 'terminado'))
    await nav.esperar(500)
    comprobar('Terminar: ofrece el paquete final', 'paquete final' in await nav.texto('#dialogo-texto'))
    await nav.pulsar_opcion_dialogo(0, 600)
    nombres = await nav.evaluar('window.descargasDePrueba.map(d => d.nombre)')
    comprobar('Paquete final: ROADMAP.md y DIARIO.md', nombres == ['ROADMAP.md', 'DIARIO.md'], str(nombres))
    comprobar('Terminado: con fecha', await nav.evaluar(f'store.get("proyectos", "{proyecto}").then(p => p.terminadoEl)') == hoy)

    # Importar desde el botón (con el selector de ficheros simulado)
    await nav.evaluar('pedirFicheroTexto = async () => ({ nombre: "ROADMAP.md", texto: "- [ ] Paso importado\\n" }); 0')
    await nav.pulsar('[data-accion="importar-roadmap"]', 500)
    comprobar('Importar desde el botón: enseña el diálogo', await nav.evaluar('document.querySelector("#dialogo").open'))
    await nav.pulsar_opcion_dialogo(0, 700)
    textos = await nav.evaluar(f'{js_pasos(proyecto)}.then(p => pasosVigentes(p).map(x => x.texto))')
    comprobar('Importar desde el botón: aplica (nuevo + los que ya no están, descartados)', textos == ['Paso importado'], str(textos))
    await abrir_subpestana_proyectos(nav, 'tablero', 600)
    comprobar('Tablero: el proyecto terminado pasa a «Terminados»', 'Vista de prueba' in await nav.evaluar('[...document.querySelectorAll("[aria-labelledby=columna-terminado] .tarjeta-proyecto")].map(t => t.textContent).join()'))
    comprobar('Proyecto inexistente: aviso claro', await nav.evaluar('location.hash = "#proyectos/no-existe"; new Promise(r => setTimeout(() => r(document.querySelector("h1").textContent), 500))') == 'Proyecto no encontrado')


async def probar_pasos_en_hoy(nav):
    hoy = await nav.evaluar('obtenerHoy()')
    paso = await nav.evaluar(f'anadirPaso("revista", {{ texto: "Paso de hoy", fecha: "{hoy}" }})')
    pausado = await crear_proyecto_de_prueba(nav, 'En pausa', '2026-10-01', [('Paso pausado', False, hoy)])
    await nav.evaluar(f'cambiarEstadoProyecto("{pausado}", "en-pausa")')
    elementos = await nav.evaluar('leerTareasYPasos()')
    comprobar('Pasos con fecha: entran los de proyectos En curso, no los En pausa',
              any(e.get('pasoId') == paso['id'] for e in elementos) and not any(e.get('titulo') == 'Paso pausado' for e in elementos))
    # Un día antes que la pendiente más antigua (otras pruebas guardan tareas con fecha fija: con otro «hoy» pueden ser muy antiguas)
    mas_antigua = await nav.evaluar('leerTareasYPasos().then(l => l.filter(t => !t.hecha && t.fecha).map(t => t.fecha).sort()[0] || obtenerHoy())')
    antiguo = await nav.evaluar(f'anadirPaso("revista", {{ texto: "Paso muy atrasado", fecha: sumarDias("{mas_antigua}", -1) }})')
    comprobar('Foco: propone un paso si es lo más urgente', await nav.evaluar('leerTareasYPasos().then(l => calcularFocoPropuesto(l).id)') == 'paso:' + antiguo['id'])
    await nav.evaluar(f'store.remove("pasos", "{antiguo["id"]}")')

    await nav.evaluar('location.hash = "#hoy/proximas"')
    await nav.esperar(700)
    en_proximas = 'Paso de hoy' in await nav.texto('[aria-labelledby=titulo-proximos]')
    await nav.evaluar('location.hash = "#hoy/ahora"; 0')
    await nav.esperar(500)
    comprobar('Para hoy: el paso con fecha de hoy sale en «Próximas tareas» y no en «Para hoy» hasta elegirlo',
              en_proximas and 'Paso de hoy' not in await nav.texto('[data-lista=para-hoy]'))
    await elegir_para_hoy(nav, 'paso:' + paso['id'])
    comprobar('Para hoy: elegir un paso guarda un documento de tipo paso (Etapa 5)',
              {'id': f'paso-paso:{paso["id"]}', 'tipo': 'paso', 'refId': f'paso:{paso["id"]}', 'dia': hoy} in await nav.evaluar('store.list("paraHoy")'))
    comprobar('Para hoy: el paso sale con el chip «Proyectos · nombre»',
              'Paso de hoy' in await nav.texto('[data-lista=para-hoy]') and 'Proyectos · Revista literaria' in await nav.texto('[data-lista=para-hoy]'))
    comprobar('Calendario: el día del paso lleva señal', await nav.evaluar(f'!!document.querySelector(\'.dia-calendario[data-dia="{hoy}"] .senal-fecha\')'))
    contador_antes = int(await nav.texto('#pestana-cajon .contador'))
    await nav.pulsar(f'[data-lista=para-hoy] [data-paso-id="{paso["id"]}"]', 700)
    comprobar('Marcar el paso desde Hoy lo marca en el proyecto', await nav.evaluar(f'store.get("pasos", "{paso["id"]}").then(p => p.hecho && p.fechaHecho === obtenerHoy())'))
    comprobar('El contador baja al marcar el paso', int(await nav.texto('#pestana-cajon .contador')) == contador_antes - 1)
    comprobar('El paso hecho cuenta en la gráfica semanal',
              await nav.evaluar('leerTareasYPasos().then(l => l.some(e => e.esPaso && e.hecha && e.fechaHecha === obtenerHoy()))'))
    await nav.pulsar('#notificacion-accion', 600)
    comprobar('«Deshacer» del paso desde Hoy', await nav.evaluar(f'store.get("pasos", "{paso["id"]}").then(p => !p.hecho)'))
    await nav.evaluar(f'store.remove("pasos", "{paso["id"]}")')


async def probar_proyectos_movil(nav, carpeta):
    await nav.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
    await nav.evaluar('location.hash = "#proyectos/revista"; location.reload()')
    await nav.esperar(1500)
    ancho = await nav.evaluar('document.documentElement.scrollWidth')
    comprobar('Proyecto en móvil: sin scroll horizontal', ancho <= ANCHO_MOVIL, str(ancho))
    # Margen de medio píxel: el navegador a veces mide 43,99997 px en una caja de 44 px (redondeo, no un fallo)
    pequenos = await nav.evaluar(f'[...document.querySelectorAll("main button, main select, main input:not([type=checkbox]):not([type=radio]), main .opciones-chip span, main .casilla, main summary")].filter(e => e.offsetParent).filter(e => e.getBoundingClientRect().height < {TOQUE_MINIMO_PX} - 0.5).map(e => e.className || e.tagName)')
    comprobar(f'Proyecto en móvil: objetivos táctiles ≥ {TOQUE_MINIMO_PX} px', len(pequenos) == 0, str(pequenos[:5]))
    await nav.captura(os.path.join(carpeta, 'proyecto-movil.png'))
    await abrir_subpestana_proyectos(nav, 'tablero', 700)
    ancho = await nav.evaluar('document.documentElement.scrollWidth')
    comprobar('Tablero en móvil: sin scroll horizontal', ancho <= ANCHO_MOVIL, str(ancho))
    await nav.enviar('Emulation.clearDeviceMetricsOverride')
    await nav.evaluar('location.hash = "#proyectos/revista"')
    await nav.esperar(700)
    await nav.captura(os.path.join(carpeta, 'proyecto-escritorio.png'))
    await abrir_subpestana_proyectos(nav, 'tablero', 700)
    await nav.captura(os.path.join(carpeta, 'proyectos-tablero.png'))


async def probar_terminar_proyecto(nav):
    hoy = await nav.evaluar('obtenerHoy()')

    # Proyecto de un solo paso: al marcarlo, primero la línea del diario (M-06, paso d) y después pregunta; «Terminar
    # proyecto» lo termina y ofrece el paquete
    uno = await crear_proyecto_de_prueba(nav, 'Un solo paso', hoy, [('Único paso', False, None)])
    paso_unico = (await nav.evaluar(js_pasos(uno)))[0]['id']
    await nav.evaluar(f'location.hash = "#proyectos/{uno}"')
    await nav.esperar(600)
    await nav.pulsar(f'[data-paso-marcar="{paso_unico}"]', 600)
    comprobar('Un solo paso: al marcarlo, primero la línea del diario (sin preguntar todavía)',
              await nav.se_ve('#linea-diario') and not await dialogo_abierto(nav))
    await pulsar_si_existe(nav, '[data-accion="descartar-propuesta-diario"]', 700)
    comprobar('Un solo paso: tras contestar el diario pregunta «Terminar proyecto / Todavía no»',
              await dialogo_abierto(nav) and await nav.evaluar('[...document.querySelectorAll("#dialogo-botones button")].map(b => b.textContent).join("|")') == 'Todavía no|Terminar proyecto')
    comprobar('Mientras pregunta, el estado no cambia solo', await nav.evaluar(f'store.get("proyectos", "{uno}").then(p => p.estado)') == 'en-curso')
    await pulsar_si_existe(nav, '#dialogo-botones [data-indice="0"]', 600)
    comprobar('«Terminar proyecto»: ofrece el paquete final', await dialogo_abierto(nav) and 'paquete final' in await nav.texto('#dialogo-texto'))
    await pulsar_si_existe(nav, '#dialogo-botones [data-indice="-1"]', 600)
    comprobar('«Terminar proyecto»: queda Terminado con fecha',
              await nav.evaluar(f'store.get("proyectos", "{uno}").then(p => p.estado === "terminado" && p.terminadoEl === obtenerHoy())'))

    # Proyecto de varios pasos: solo pregunta con el último; «Todavía no» no vuelve a avisar con el mismo paso
    varios = await crear_proyecto_de_prueba(nav, 'Varios pasos', hoy, [('Paso 1', False, None), ('Paso 2', False, None), ('Paso 3', False, None)])
    pasos = [p['id'] for p in await nav.evaluar(js_pasos(varios))]
    await nav.evaluar(f'location.hash = "#proyectos/{varios}"')
    await nav.esperar(600)
    await nav.pulsar(f'[data-paso-marcar="{pasos[0]}"]', 600)
    await nav.pulsar(f'[data-paso-marcar="{pasos[1]}"]', 600)
    comprobar('Varios pasos: no pregunta mientras quedan pasos', not await dialogo_abierto(nav))
    await nav.pulsar(f'[data-paso-marcar="{pasos[2]}"]', 600)
    linea_antes = await nav.se_ve('#linea-diario') and not await dialogo_abierto(nav)
    await pulsar_si_existe(nav, '[data-accion="descartar-propuesta-diario"]', 700)
    comprobar('Varios pasos: con el último, primero la línea del diario y después pregunta', linea_antes and await dialogo_abierto(nav))
    await pulsar_si_existe(nav, '#dialogo-botones [data-indice="-1"]', 600)
    comprobar('«Todavía no»: sigue En curso y se apunta con qué paso',
              await nav.evaluar(f'store.get("proyectos", "{varios}").then(p => p.estado === "en-curso" && p.todaviaNoTerminarConPaso === "{pasos[2]}")'))
    await nav.pulsar(f'[data-paso-marcar="{pasos[2]}"]', 600)
    comprobar('Desmarcar el último paso: no pregunta', not await dialogo_abierto(nav))
    await nav.pulsar(f'[data-paso-marcar="{pasos[2]}"]', 600)
    await pulsar_si_existe(nav, '[data-accion="descartar-propuesta-diario"]', 700)
    comprobar('Volver a marcar el mismo paso tras «Todavía no»: no vuelve a avisar', not await dialogo_abierto(nav)
              and await nav.evaluar(f'store.get("proyectos", "{varios}").then(p => p.estado)') == 'en-curso')
    await nav.evaluar('(f => { f.elements.texto.value = "Paso 4"; f.requestSubmit(); })(document.querySelector("#form-nuevo-paso"))')
    await nav.esperar(600)
    cuarto = next(p['id'] for p in await nav.evaluar(js_pasos(varios)) if p['texto'] == 'Paso 4')
    await nav.pulsar(f'[data-paso-marcar="{cuarto}"]', 600)
    await pulsar_si_existe(nav, '[data-accion="descartar-propuesta-diario"]', 700)
    comprobar('Al completar otro paso (el nuevo último), vuelve a preguntar', await dialogo_abierto(nav))
    await pulsar_si_existe(nav, '#dialogo-botones [data-indice="-1"]', 600)

    # Desde Hoy, con «Deshacer» después del aviso
    desde_hoy = await crear_proyecto_de_prueba(nav, 'Desde Hoy', hoy, [('Paso con fecha de hoy', False, hoy)])
    paso_hoy = (await nav.evaluar(js_pasos(desde_hoy)))[0]['id']
    await nav.evaluar('location.hash = "#hoy/ahora"')
    await nav.esperar(700)
    await elegir_para_hoy(nav, 'paso:' + paso_hoy)
    await nav.pulsar(f'[data-lista=para-hoy] [data-paso-id="{paso_hoy}"]', 700)
    comprobar('Desde Hoy: completar el último paso también pregunta', await dialogo_abierto(nav))
    await nav.pulsar_opcion_dialogo(-1, 600)
    comprobar('Desde Hoy: tras «Todavía no» sale «Deshacer»', await nav.se_ve('#notificacion-accion'))
    await nav.pulsar('#notificacion-accion', 700)
    comprobar('Deshacer el paso tras el aviso: vuelve a pendiente y el proyecto sigue En curso',
              await nav.evaluar(f'store.get("pasos", "{paso_hoy}").then(p => !p.hecho)')
              and await nav.evaluar(f'store.get("proyectos", "{desde_hoy}").then(p => p.estado)') == 'en-curso')
    await nav.pulsar(f'[data-lista=para-hoy] [data-paso-id="{paso_hoy}"]', 700)
    # Desde M-06 (paso d), «Deshacer» deshace todo lo del clic, también el «Todavía no»: al marcarlo otra vez, pregunta
    comprobar('Marcarlo otra vez tras deshacer: vuelve a preguntar («Deshacer» quitó también el «Todavía no»)', await dialogo_abierto(nav))
    await pulsar_si_existe(nav, '#dialogo-botones [data-indice="-1"]', 600)
    for proyecto in [uno, varios, desde_hoy]:
        await nav.evaluar(f'cambiarEstadoProyecto("{proyecto}", "terminado")')


# ---------------------------------------------------------------------------
# Etapa 4b: inactividad, metas, pasos por semana, revisión semanal y diario editable
# ---------------------------------------------------------------------------

async def probar_logica_seguimiento(nav):
    hoy = '2026-11-18'  # miércoles; se pasa como parámetro
    def proyecto(estado, dias):
        return json.dumps({'estado': estado, 'ultimaActividad': f'__{dias}__'}).replace(f'"__{dias}__"', f'sumarDias("{hoy}", -{dias})')
    comprobar('Inactividad: 14 días En curso = inactivo', await nav.evaluar(f'estaInactivo({proyecto("en-curso", 14)}, "{hoy}")') is True)
    comprobar('Inactividad: 13 días = aún no', await nav.evaluar(f'estaInactivo({proyecto("en-curso", 13)}, "{hoy}")') is False)
    comprobar('Inactividad: solo En curso (En pausa, nunca)', await nav.evaluar(f'estaInactivo({proyecto("en-pausa", 30)}, "{hoy}")') is False)
    comprobar('Inactividad: sin «ultimaActividad» cuenta desde «creado»', await nav.evaluar(f'diasSinActividad({{ estado: "en-curso", creado: "2026-11-01" }}, "{hoy}")') == 17)
    orden = await nav.evaluar(f'listarProyectosInactivos([{{ id: "a", estado: "en-curso", ultimaActividad: "2026-10-30" }}, {{ id: "b", estado: "en-curso", ultimaActividad: "2026-10-01" }}, {{ id: "c", estado: "en-curso", ultimaActividad: "{hoy}" }}], "{hoy}").map(p => p.id).join()')
    comprobar('Inactivos: del más parado al menos', orden == 'b,a', orden)

    # Metas
    proyectos = [{'id': 'x', 'nombre': 'X', 'estado': 'terminado'}, {'id': 'y', 'nombre': 'Y', 'estado': 'en-curso'}]
    pasos = [{'id': 'p1', 'proyectoId': 'y', 'orden': 1, 'hecho': True}, {'id': 'p2', 'proyectoId': 'y', 'orden': 2, 'hecho': False},
             {'id': 'p3', 'proyectoId': 'y', 'orden': 3, 'hecho': True, 'descartado': True}, {'id': 'p4', 'proyectoId': 'x', 'orden': 1, 'hecho': True}]
    def avance(meta):
        return nav.evaluar(f'calcularAvanceMeta({json.dumps(meta)}, {json.dumps(proyectos)}, {json.dumps(pasos)})')
    por_pasos = await avance({'proyectoIds': ['x', 'y'], 'pasoIds': ['p1', 'p2', 'p3']})
    comprobar('Meta con pasos: manda lo más concreto y no cuenta descartados', por_pasos['texto'] == '1 de 2 pasos' and por_pasos['porcentaje'] == 50, str(por_pasos))
    un_proyecto = await avance({'proyectoIds': ['y'], 'pasoIds': []})
    comprobar('Meta con un proyecto: su avance', un_proyecto['porcentaje'] == 50 and '«Y»' in un_proyecto['detalle'], str(un_proyecto))
    varios = await avance({'proyectoIds': ['x', 'y']})
    comprobar('Meta con varios proyectos: terminados y el más avanzado', varios['texto'] == '1 de 2 terminados' and '«X» (100 %)' in varios['detalle'], str(varios))
    comprobar('Meta sin vincular: 0 % sin errores', (await avance({'texto': 'Suelta'}))['porcentaje'] == 0)

    # Pasos completados por semana (5 semanas, la última la actual)
    hechos = [{'proyectoId': 'y', 'hecho': True, 'fechaHecho': f} for f in ['2026-11-16', '2026-11-18', '2026-11-10', '2026-10-19', '2026-10-01']]
    hechos.append({'proyectoId': 'x', 'hecho': True, 'fechaHecho': '2026-11-17'})
    hechos.append({'proyectoId': 'y', 'hecho': True, 'fechaHecho': '2026-11-17', 'descartado': True})
    semanas = await nav.evaluar(f'contarPasosPorSemana({json.dumps(hechos)}, "{hoy}")')
    comprobar('Pasos por semana: 5 semanas desde el lunes, la última la actual',
              [s['lunes'] for s in semanas] == ['2026-10-19', '2026-10-26', '2026-11-02', '2026-11-09', '2026-11-16'], str(semanas))
    comprobar('Pasos por semana: cuenta cada semana (sin descartados ni semanas fuera)', [s['cantidad'] for s in semanas] == [1, 0, 0, 1, 3])
    filtradas = await nav.evaluar(f'contarPasosPorSemana({json.dumps(hechos)}, "{hoy}", 5, "y").map(s => s.cantidad)')
    comprobar('Pasos por semana: filtro por proyecto', filtradas == [1, 0, 0, 1, 2], str(filtradas))

    # Revisión semanal
    grupos = await nav.evaluar(f'pasosHechosEnSemana([{{ id: "a", proyectoId: "y", texto: "Diseñar Hoy", hecho: true, fechaHecho: "2026-11-17" }}, {{ id: "b", proyectoId: "y", texto: "Diseñar Estudios", hecho: true, fechaHecho: "2026-11-22" }}, {{ id: "c", proyectoId: "x", texto: "Fuera", hecho: true, fechaHecho: "2026-11-23" }}], {json.dumps(proyectos)}, calcularSemana("{hoy}"))')
    borrador = await nav.evaluar(f'generarBorradorRevision({json.dumps(grupos)})')
    comprobar('Revisión: borrador con los pasos de lunes a domingo, por proyecto', borrador == 'Y: Diseñar Hoy; Diseñar Estudios.', borrador)
    comprobar('Revisión: resumen de la semana', await nav.evaluar(f'resumirSemanaDeProyectos({json.dumps(grupos)})') == 'Esta semana: 2 pasos completados en 1 proyecto.')
    texto = await nav.evaluar('componerTextoRevision({ avanzado: "Mucho", bloquea: "  ", prioridad: "Terminar" })')
    comprobar('Revisión: las partes vacías no se escriben', texto == '¿Qué he avanzado?\nMucho\n\nPrioridad de la próxima semana\nTerminar', repr(texto))
    comprobar('Revisión: se encuentra la de esta semana', await nav.evaluar(f'revisionDeLaSemana([{{ tipo: "revision", fecha: "2026-11-15" }}, {{ id: "r", tipo: "revision", fecha: "2026-11-22" }}], calcularSemana("{hoy}")).id') == 'r')


async def probar_pagina_seguimiento(nav, carpeta):
    hoy = await nav.evaluar('obtenerHoy()')
    # Inactividad: el Rutas del ejemplo lleva más de 14 días parado (las fechas del ejemplo se mueven con hoy)
    await abrir_subpestana_proyectos(nav, 'tablero', 700)
    dias_rutas = await nav.evaluar('store.get("proyectos", "rutas").then(p => diasSinActividad(p, obtenerHoy()))')
    comprobar('Aviso de inactividad de Rutas con sus días', f'lleva {dias_rutas} días sin avances' in await nav.texto('main') and dias_rutas >= 14, str(dias_rutas))
    comprobar('Tarjeta con la etiqueta «Inactivo N días»', f'Inactivo {dias_rutas} días' in await nav.evaluar('[...document.querySelectorAll(".tarjeta-proyecto")].find(t => t.textContent.includes("Rutas")).textContent'))
    await nav.pulsar('[data-accion="pausar-proyecto"][data-proyecto="rutas"]', 600)
    comprobar('«Pausar proyecto»: pasa a En pausa y el aviso desaparece',
              await nav.evaluar('store.get("proyectos", "rutas").then(p => p.estado)') == 'en-pausa'
              and not await nav.evaluar('!!document.querySelector(\'[data-accion="retomar-proyecto"][data-proyecto="rutas"]\')'))
    await nav.evaluar('cambiarEstadoProyecto("rutas", "en-curso")')
    await nav.esperar(500)
    await nav.pulsar('[data-accion="retomar-proyecto"][data-proyecto="rutas"]', 900)
    siguiente = await nav.evaluar('store.list("pasos").then(l => siguientePaso(pasosDelProyecto(l, "rutas")).id)')
    comprobar('«Retomar»: abre el proyecto con el foco en el siguiente paso',
              await nav.evaluar('location.hash') == '#proyectos/rutas' and await nav.evaluar('document.activeElement.dataset.claveFoco') == f'marcar-{siguiente}')
    comprobar('«Retomar» cuenta como actividad', await nav.evaluar('store.get("proyectos", "rutas").then(p => p.ultimaActividad)') == hoy)

    # Metas
    await abrir_subpestana_proyectos(nav, 'seguimiento', 700)
    comprobar('Metas del ejemplo con su avance calculado', '3 terminados' in await nav.texto('#titulo-metas ~ .lista-metas') and '0 de 1 paso' in await nav.texto('#titulo-metas ~ .lista-metas'))
    await nav.pulsar('[data-accion="nueva-meta"]', 400)
    comprobar('«Añadir meta»: foco en el texto', await nav.evaluar('document.activeElement.id') == 'meta-nueva-texto')
    await nav.evaluar('document.querySelector("[data-formulario=meta]").requestSubmit()')
    await nav.esperar(200)
    comprobar('Meta vacía: error', await nav.se_ve('#meta-nueva-error'))
    await nav.evaluar('''(f => {
        f.elements.texto.value = "Entregar el Revista";
        f.querySelector('input[name="pasoIds"][value="p04"]').checked = true;
        f.querySelector('input[name="proyectoIds"][value="revista"]').checked = true;
        f.requestSubmit();
    })(document.querySelector("[data-formulario=meta]"))''')
    await nav.esperar(600)
    meta = await nav.evaluar('store.list("metas").then(l => l.find(m => m.texto === "Entregar el Revista"))')
    comprobar('Meta nueva con proyecto y paso vinculados', meta and meta['pasoIds'] == ['p04'] and meta['proyectoIds'] == ['revista'], str(meta))
    comprobar('Meta nueva: el avance sale del paso («0 de 1 paso»)', '0 de 1 paso' in await nav.evaluar('[...document.querySelectorAll(".meta")].find(m => m.textContent.includes("Entregar el Revista")).textContent'))
    await nav.pulsar(f'[data-accion="editar-meta"][data-meta="{meta["id"]}"]', 400)
    await nav.evaluar('(f => { f.elements.texto.value = "Entregar el Revista a tiempo"; f.requestSubmit(); })(document.querySelector("[data-formulario=meta][data-meta]"))')
    await nav.esperar(600)
    comprobar('Editar meta', await nav.evaluar(f'store.get("metas", "{meta["id"]}").then(m => m.texto)') == 'Entregar el Revista a tiempo')
    await nav.pulsar(f'[data-accion="borrar-meta"][data-meta="{meta["id"]}"]', 500)
    comprobar('Borrar meta (con «Deshacer»)', await nav.evaluar(f'store.get("metas", "{meta["id"]}")') is None and await nav.se_ve('#notificacion-accion'))
    await nav.pulsar('#notificacion-accion', 500)
    comprobar('«Deshacer» recupera la meta', await nav.evaluar(f'store.get("metas", "{meta["id"]}").then(m => m.texto)') == 'Entregar el Revista a tiempo')

    # Pasos completados por semana, con filtro
    await nav.pulsar('[data-accion="filtrar-semanas"][data-proyecto="revista"]', 500)
    esperado = await nav.evaluar('store.list("pasos").then(l => contarPasosPorSemana(l, obtenerHoy(), valorAjuste("semanasGraficaPasos"), "revista").map(s => s.cantidad))')
    comprobar('Pasos por semana: el filtro queda marcado y la tabla cuenta solo ese proyecto',
              await nav.evaluar('document.querySelector(\'[data-accion="filtrar-semanas"][data-proyecto="revista"]\').getAttribute("aria-pressed")') == 'true'
              and await nav.evaluar('[...document.querySelectorAll("#titulo-pasos-semana ~ .solo-lector td")].map(td => Number(td.textContent))') == esperado, str(esperado))
    comprobar('Pasos por semana: la barra de la semana en curso (la última) es la suave',
              await nav.evaluar('[...document.querySelectorAll("#titulo-pasos-semana ~ svg rect")].map(r => r.classList.contains("suave"))') == [False] * 4 + [True])
    await nav.pulsar('[data-accion="filtrar-semanas"][data-proyecto=""]', 400)

    # Revisión semanal: se simula el domingo de esta semana (no depende del día en que se ejecuta)
    domingo = await nav.evaluar('calcularSemana(obtenerHoy())[6]')
    lunes = await nav.evaluar('calcularSemana(obtenerHoy())[0]')
    await nav.evaluar(f'simularHoy("{domingo}")')
    await nav.evaluar(f'anadirPaso("revista", {{ texto: "Paso del domingo" }}).then(p => marcarPaso(p.id, true, "{domingo}"))')
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(700)
    comprobar('Domingo en Hoy: aviso «toca la revisión semanal»', await nav.se_ve('.aviso-toca-hoy') and 'revisión semanal' in await nav.texto('main'))
    await nav.pulsar('[data-accion="empezar-revision"]', 900)
    comprobar('«Empezar la revisión»: lleva a Seguimiento con el foco en el borrador',
              await nav.evaluar('location.hash') == '#proyectos/seguimiento' and await nav.evaluar('document.activeElement.id') == 'revision-avanzado')
    comprobar('Domingo: la revisión dice «Toca hoy · domingo»', 'Toca hoy · domingo' in await nav.texto('#titulo-revision + *'))
    comprobar('Borrador con los pasos de la semana', 'Revista literaria: ' in await nav.evaluar('document.querySelector("#revision-avanzado").value')
              and 'Paso del domingo' in await nav.evaluar('document.querySelector("#revision-avanzado").value'))
    await nav.evaluar('(f => { f.elements.avanzado.value = ""; f.requestSubmit(); })(document.querySelector("#form-revision"))')
    await nav.esperar(200)
    comprobar('Revisión vacía: error', await nav.se_ve('#revision-error'))
    await nav.evaluar('(f => { f.elements.avanzado.value = "Avancé el Revista"; f.elements.prioridad.value = "Entregarlo"; f.requestSubmit(); })(document.querySelector("#form-revision"))')
    await nav.esperar(700)
    revision = await nav.evaluar(f'store.list("diario").then(l => revisionDeLaSemana(l, calcularSemana("{domingo}")))')
    comprobar('Revisión guardada en el diario general (tipo «revision»)',
              revision and revision['tipo'] == 'revision' and revision['proyectoId'] is None and revision['fecha'] == domingo
              and revision['texto'] == '¿Qué he avanzado?\nAvancé el Revista\n\nPrioridad de la próxima semana\nEntregarlo', str(revision))
    comprobar('Tras guardarla: «Hecha esta semana»', 'Hecha esta semana' in await nav.texto('main'))
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(600)
    comprobar('Tras guardarla, el aviso del domingo desaparece de Hoy', not await nav.evaluar('!!document.querySelector("[data-accion=empezar-revision]")'))
    await nav.evaluar(f'simularHoy("{lunes}")')
    await nav.esperar(500)
    comprobar('Otro día de la semana: sin aviso en Hoy', not await nav.evaluar('!!document.querySelector("[data-accion=empezar-revision]")'))
    await nav.evaluar('simularHoy(null)')
    await abrir_subpestana_proyectos(nav, 'seguimiento', 700)

    # Revisiones anteriores y diario: editar y borrar (con «Deshacer»)
    await nav.pulsar('[data-accion="ver-revisiones"]', 500)
    comprobar('«Ver anteriores» enseña las revisiones pasadas', 'Elegir los 12 textos' in await nav.texto('#titulo-revision ~ .lista-diario:last-of-type, main'))
    await nav.pulsar('[data-accion="editar-entrada"][data-entrada="d4"]', 500)
    comprobar('Editar una revisión: foco en el texto', await nav.evaluar('document.activeElement.name') == 'texto')
    await nav.evaluar('(f => { f.elements.texto.value = "Revisión corregida"; f.requestSubmit(); })(document.querySelector("[data-formulario=editar-entrada]"))')
    await nav.esperar(500)
    corregida = await nav.evaluar('store.get("diario", "d4")')
    comprobar('Editar una revisión: guarda el texto y conserva el tipo', corregida['texto'] == 'Revisión corregida' and corregida['tipo'] == 'revision')
    await nav.pulsar('[data-accion="borrar-entrada"][data-entrada="d4"]', 500)
    comprobar('Borrar una revisión (con «Deshacer»)', await nav.evaluar('store.get("diario", "d4")') is None and await nav.se_ve('#notificacion-accion'))
    await nav.pulsar('#notificacion-accion', 500)
    comprobar('«Deshacer» recupera la revisión tal cual', await nav.evaluar('store.get("diario", "d4")') == corregida)
    await nav.captura(os.path.join(carpeta, 'proyectos-seguimiento.png'))

    await nav.evaluar('location.hash = "#proyectos/revista"')
    await nav.esperar(700)
    await nav.pulsar('[data-accion="editar-entrada"][data-entrada="d1"]', 500)
    await nav.evaluar('(f => { f.elements.texto.value = "Estructura definida."; f.elements.fecha.value = "2026-10-22"; f.requestSubmit(); })(document.querySelector("[data-formulario=editar-entrada]"))')
    await nav.esperar(500)
    comprobar('Diario del proyecto: editar texto y fecha', await nav.evaluar('store.get("diario", "d1").then(e => e.texto + "|" + e.fecha)') == 'Estructura definida.|2026-10-22')
    await nav.pulsar('[data-accion="borrar-entrada"][data-entrada="d1"]', 500)
    comprobar('Diario del proyecto: borrar', await nav.evaluar('store.get("diario", "d1")') is None)
    await nav.pulsar('#notificacion-accion', 500)
    comprobar('Diario del proyecto: «Deshacer»', await nav.evaluar('store.get("diario", "d1").then(e => e.proyectoId)') == 'revista')

    # Resumen de Proyectos en Hoy
    await nav.evaluar('location.hash = "#hoy/semana"')
    await nav.esperar(700)
    resumen = await nav.texto('#titulo-resumen-proyectos ~ *')
    comprobar('Hoy: el resumen de Proyectos ya no es un hueco', 'en curso' in await nav.evaluar('document.querySelector("#titulo-resumen-proyectos").parentElement.textContent')
              and 'Siguiente:' in await nav.evaluar('document.querySelector("#titulo-resumen-proyectos").parentElement.textContent'), str(resumen))


async def probar_botones_revision_estrecha(nav):
    """Revisión de la versión 21 (I-17): con una revisión semanal guardada de varias líneas, al estrechar la página
    (600 a 1000 px), «Editar» y «Borrar» siguen midiendo lo de un botón y van arriba, junto al texto; no se estiran en
    una columna hasta abajo. Las revisiones de esta semana que hubiera se apartan y se devuelven. Texto inventado."""
    texto = ('¿Qué he avanzado?\n- Proyecto inventado: paso uno hecho, paso dos hecho y una nota algo más larga para que ocupe varias líneas\n\n'
             '¿Qué me bloquea?\nNada inventado que contar\n\nPrioridad de la próxima semana\nTerminar el paso tres del proyecto inventado')
    await abrir_subpestana_proyectos(nav, 'seguimiento', 700)
    apartadas = await nav.evaluar('''(async (semana) => {
        const deLaSemana = (await store.list("diario")).filter((e) => e.tipo === "revision" && semana.includes(e.fecha));
        for (const e of deLaSemana) await store.remove("diario", e.id);
        return deLaSemana; })(calcularSemana(obtenerHoy()))''')
    await nav.evaluar(f'store.set("diario", "rev-inventada", {{ id: "rev-inventada", tipo: "revision", fecha: obtenerHoy(), texto: {json.dumps(texto, ensure_ascii=False)} }})')
    medidas = {}
    try:
        # 600 px es móvil (sin barra lateral); en PC se suman los 208 px de la barra lateral para que la columna del contenido mida lo de siempre
        for ancho, ventana in ((600, 600), (800, 800 + ANCHO_BARRA_LATERAL_PX), (1000, 1000 + ANCHO_BARRA_LATERAL_PX)):
            await nav.enviar('Emulation.setDeviceMetricsOverride', width=ventana, height=ALTO_ESCRITORIO, deviceScaleFactor=1, mobile=False)
            await nav.esperar(400)
            medidas[ancho] = await nav.evaluar('''(li => li ? {
                texto: Math.round(li.querySelector(".entrada-diario-texto").getBoundingClientRect().top),
                botones: [...li.querySelectorAll(".botones .boton")].map((b) => (r => [Math.round(r.top), Math.round(r.height)])(b.getBoundingClientRect())) } : null
              )(document.querySelector('.entrada-diario:has([data-entrada="rev-inventada"])'))''')
    finally:
        await nav.enviar('Emulation.clearDeviceMetricsOverride')
        await nav.evaluar('store.remove("diario", "rev-inventada")')
        await nav.evaluar(f'Promise.all({json.dumps(apartadas or [], ensure_ascii=False)}.map((e) => store.set("diario", e.id, e)))')
        await nav.esperar(400)
    bien = lambda m: bool(m) and len(m['botones']) == 2 and all(alto <= ALTO_MAXIMO_BOTON_FILA and arriba == m['texto'] for arriba, alto in m['botones'])
    comprobar('Revisión semanal a 600, 800 y 1000 px: «Editar» y «Borrar» miden lo de un botón y van arriba, junto al texto (no en una columna hasta abajo)',
              all(bien(m) for m in medidas.values()), str(medidas))


async def probar_copia_etapa4(nav):
    # Un proyecto con todos los campos nuevos de la Etapa 4
    hoy = await nav.evaluar('obtenerHoy()')
    proyecto = await crear_proyecto_de_prueba(nav, 'Copia completa', '2026-10-01', [('Primero', True, '2026-10-05')])
    await nav.evaluar(f'editarProyecto("{proyecto}", {{ descripcion: "Con todo", enlaces: {{ repositorio: "https://ejemplo.org/r" }}, todaviaNoTerminarConPaso: "x" }})')
    await nav.evaluar(f'anadirPaso("{proyecto}", {{ texto: "Añadido después" }}, "2026-10-10")')
    await nav.evaluar(f'cambiarEstadoProyecto("{proyecto}", "terminado")')
    await nav.evaluar(f'editarProyecto("{proyecto}", {{ todaviaNoTerminarConPaso: "x" }})')
    await nav.evaluar(f'store.list("pasos").then(l => pasosDelProyecto(l, "{proyecto}")).then(p => crearMeta({{ texto: "Meta de copia", proyectoIds: ["{proyecto}"], pasoIds: [p[0].id] }}))')
    await nav.evaluar('guardarRevisionSemanal({ avanzado: "Para la copia" })')
    await nav.evaluar('window.descargasDePrueba = []; descargarFichero = (nombre, contenido) => window.descargasDePrueba.push({ nombre, contenido }); 0')
    await nav.evaluar('exportarCopia()')
    copia = json.loads(await nav.evaluar('window.descargasDePrueba.find(d => d.nombre.endsWith(".json")).contenido'))
    col = copia['colecciones']
    p = next(x for x in col['proyectos'] if x['id'] == proyecto)
    anadido = next(x for x in col['pasos'] if x['texto'] == 'Añadido después')
    meta = next(x for x in col['metas'] if x['texto'] == 'Meta de copia')
    revision = next(x for x in col['diario'] if x['texto'] == '¿Qué he avanzado?\nPara la copia')
    comprobar('Copia: proyecto con descripcion, creado, terminadoEl, enlaces y todaviaNoTerminarConPaso',
              all(k in p for k in ['descripcion', 'creado', 'terminadoEl', 'enlaces', 'todaviaNoTerminarConPaso']) and p['enlaces'] == {'repositorio': 'https://ejemplo.org/r'}, str(p))
    comprobar('Copia: paso con añadidoEl', anadido.get('añadidoEl') == '2026-10-10')
    comprobar('Copia: meta con pasoIds', len(meta.get('pasoIds', [])) == 1)
    comprobar('Copia: revisión con tipo «revision»', revision.get('tipo') == 'revision' and revision['proyectoId'] is None)
    # Restaurarla devuelve exactamente lo mismo
    await nav.evaluar('borrarTodosLosDatos(); 0')
    await nav.esperar(300)
    await nav.pulsar_opcion_dialogo(0, 1500)
    await nav.evaluar('pedirFicheroJSON = async () => (' + json.dumps(copia) + ')')
    await nav.evaluar('importarCopia()')
    await nav.esperar(1500)
    iguales = True
    for nombre in ['proyectos', 'pasos', 'metas', 'diario']:
        restaurados = sorted(await nav.evaluar(f'store.list("{nombre}")'), key=lambda d: d['id'])
        iguales = iguales and restaurados == sorted(col[nombre], key=lambda d: d['id'])
    comprobar('Copia de la Etapa 4: se restaura sin perder ningún campo', iguales)

    # Una copia antigua (de antes de la Etapa 4) se importa sin perder nada y la página funciona
    antigua = {
        'app': 'panel-tareas', 'version': 2, 'creada': '2026-10-20T10:00:00.000Z',
        'colecciones': {
            'proyectos': [{'id': 'viejo', 'nombre': 'Proyecto viejo', 'estado': 'en-curso', 'enlaces': [], 'tareaEstudiosId': 't-no-existe', 'ultimaActividad': '2026-10-15'}],
            'pasos': [{'id': 'v1', 'proyectoId': 'viejo', 'texto': 'Paso viejo', 'orden': 1, 'hecho': False, 'fecha': '2026-10-30', 'descartado': False}],
            'diario': [{'id': 'vd', 'proyectoId': 'viejo', 'fecha': '2026-10-15', 'texto': 'Entrada sin tipo'}],
            'metas': [{'id': 'vm', 'texto': 'Meta sin pasoIds', 'proyectoIds': ['viejo']}]
        }
    }
    await nav.evaluar('pedirFicheroJSON = async () => (' + json.dumps(antigua) + ')')
    await nav.evaluar('importarCopia(); 0')
    await nav.esperar(400)
    await nav.pulsar_opcion_dialogo(0, 1500)
    conservado = True
    for nombre, documentos in antigua['colecciones'].items():
        restaurados = sorted(await nav.evaluar(f'store.list("{nombre}")'), key=lambda d: d['id'])
        conservado = conservado and restaurados == sorted(documentos, key=lambda d: d['id'])
    comprobar('Copia antigua: se importa sin perder ni cambiar nada', conservado)
    await abrir_subpestana_proyectos(nav, 'tablero', 800)
    comprobar('Copia antigua: el tablero funciona (sin NaN)', 'Proyecto viejo' in await nav.texto('main') and 'NaN' not in await nav.texto('main'))
    await abrir_subpestana_proyectos(nav, 'seguimiento', 500)
    comprobar('Copia antigua: las metas funcionan (sin NaN)', 'Meta sin pasoIds' in await nav.texto('main') and 'NaN' not in await nav.texto('main'))
    await nav.evaluar('location.hash = "#proyectos/viejo"')
    await nav.esperar(800)
    comprobar('Copia antigua: la vista del proyecto funciona (enlaces viejos, sin «creado»)', await nav.texto('h1') == 'Proyecto viejo' and 'Entrada sin tipo' in await nav.texto('main'))


async def probar_marcar_paso_sin_pisar(nav):
    """M-06, paso a: marcar un paso cambia solo hecho y fechaHecho del paso, y solo ultimaActividad del proyecto. Se
    simula otro dispositivo que, justo después de que este lea el paso (o el proyecto), cambia el texto del paso (o
    el estado del proyecto): con store.set se perdía ese cambio; con store.update se queda."""
    proyecto = await crear_proyecto_de_prueba(nav, 'Proyecto sin pisar', '2026-10-01', [('Paso original', False, None)])
    paso = (await nav.evaluar(js_pasos(proyecto)))[0]['id']
    # Al leer el paso o el proyecto (la primera vez de cada uno), el «otro dispositivo» escribe en medio
    resultado = await evaluar_o_nada(nav, f'''(async () => {{
        const leerDeVerdad = store.get;
        const yaEscrito = new Set();
        store.get = async (coleccion, id) => {{
          const documento = await leerDeVerdad.call(store, coleccion, id);
          if (!yaEscrito.has(coleccion) && (id === "{paso}" || id === "{proyecto}")) {{
            yaEscrito.add(coleccion);
            if (coleccion === "pasos") await store.update("pasos", "{paso}", {{ texto: "Texto editado en el otro" }});
            if (coleccion === "proyectos") await store.update("proyectos", "{proyecto}", {{ estado: "en-pausa" }});
          }}
          return documento;
        }};
        try {{ await marcarPaso("{paso}", true, "2026-11-12"); }} finally {{ store.get = leerDeVerdad; }}
        const p = await store.get("pasos", "{paso}"), pr = await store.get("proyectos", "{proyecto}");
        const hecho = {{ texto: p.texto, hecho: p.hecho, fechaHecho: p.fechaHecho ?? null, estado: pr.estado, actividad: pr.ultimaActividad ?? null }};
        await marcarPaso("{paso}", false, "2026-11-12");
        const deshecho = await store.get("pasos", "{paso}");
        return {{ hecho, deshecho: {{ texto: deshecho.texto, hecho: deshecho.hecho, fechaHecho: deshecho.fechaHecho ?? null }} }};
    }})()''') or {}
    comprobar('Marcar un paso (M-06, paso a): solo cambian hecho y fechaHecho; el texto editado a la vez en otro dispositivo se queda',
              resultado.get('hecho', {}).get('texto') == 'Texto editado en el otro' and resultado.get('hecho', {}).get('hecho') is True
              and resultado.get('hecho', {}).get('fechaHecho') == '2026-11-12', json.dumps(resultado, ensure_ascii=False))
    comprobar('Marcar un paso (M-06, paso a): la actividad solo cambia ultimaActividad; el estado cambiado a la vez en otro dispositivo se queda',
              resultado.get('hecho', {}).get('estado') == 'en-pausa' and resultado.get('hecho', {}).get('actividad') == '2026-11-12',
              json.dumps(resultado, ensure_ascii=False))
    comprobar('Marcar un paso (M-06, paso a): al desmarcarlo se quita fechaHecho (null = no está) y el texto sigue',
              resultado.get('deshecho') == {'texto': 'Texto editado en el otro', 'hecho': False, 'fechaHecho': None}, json.dumps(resultado, ensure_ascii=False))
    await nav.evaluar(f'store.list("pasos").then(l => Promise.all(l.filter(p => p.proyectoId === "{proyecto}").map(p => store.remove("pasos", p.id))))'
                      f'.then(() => store.remove("proyectos", "{proyecto}"))')



JS_LEER_PASOS_TABLERO = '''(nombre => {
    const tarjeta = [...document.querySelectorAll(".tarjeta-proyecto")].find(t => t.querySelector("h3").textContent.trim() === nombre);
    if (!tarjeta) return null;
    const detalles = tarjeta.querySelector("details.pasos-tablero");
    if (!detalles) return { flecha: false };
    const enlace = detalles.querySelector(".ver-pasos-tablero");
    return { flecha: true, abierto: detalles.open, resumen: detalles.querySelector("summary").textContent.trim(),
      altoResumen: detalles.querySelector("summary").getBoundingClientRect().height,
      filas: [...detalles.querySelectorAll("input[data-paso-tablero]")].map(c => c.getAttribute("aria-label")),
      altos: [...detalles.querySelectorAll(".paso-tablero .casilla")].map(c => c.getBoundingClientRect().height),
      fechas: [...detalles.querySelectorAll(".paso-tablero")].map(f => (e => e ? e.className + (e.querySelector("svg") ? "+icono" : "") : "")(f.querySelector(".fecha-vencida, .fecha-tarea"))),
      enlace: enlace && { texto: enlace.textContent.trim(), destino: enlace.getAttribute("href") } };
})'''


async def probar_pasos_desde_tablero(nav):
    """M-06, paso b: en el tablero, «Pasos pendientes (N)» plegado en cada proyecto En curso o En pausa con pendientes
    (no en Terminados ni sin pendientes); abierto, los 5 primeros en orden, con su fecha (roja con icono si está
    vencida), casillas de 44 px y «Ver los N pendientes en el proyecto»; un repintado no lo cierra; al marcar uno,
    como desde Hoy (aviso «Paso hecho», el foco a la casilla que ocupa su sitio); el último pendiente pregunta si se
    termina el proyecto y la flecha desaparece."""
    hoy = await nav.evaluar('obtenerHoy()')
    atras, adelante = await nav.evaluar(f'sumarDias("{hoy}", -2)'), await nav.evaluar(f'sumarDias("{hoy}", 3)')
    muchos = await crear_proyecto_de_prueba(nav, 'Tablero con muchos', hoy, [('Hecho antes', True, None)] + [
        (f'Pendiente {n}', False, atras if n == 1 else adelante if n == 2 else None) for n in range(1, 8)])
    pausado = await crear_proyecto_de_prueba(nav, 'Tablero pausado', hoy, [('Único pendiente', False, None)])
    terminado = await crear_proyecto_de_prueba(nav, 'Tablero terminado', hoy, [('Pendiente olvidado', False, None)])
    todo_hecho = await crear_proyecto_de_prueba(nav, 'Tablero todo hecho', hoy, [('Ya hecho', True, None)])
    await nav.evaluar(f'cambiarEstadoProyecto("{pausado}", "en-pausa").then(() => cambiarEstadoProyecto("{terminado}", "terminado"))')
    await abrir_subpestana_proyectos(nav, 'tablero', 700)
    leer = lambda nombre: evaluar_o_nada(nav, f'{JS_LEER_PASOS_TABLERO}({json.dumps(nombre)})')

    # 1) Plegado, con el número; sin flecha en Terminados ni sin pendientes
    vistos = {nombre: await leer(nombre) or {} for nombre in ('Tablero con muchos', 'Tablero pausado', 'Tablero terminado', 'Tablero todo hecho')}
    comprobar('Pasos en el tablero (M-06): «Pasos pendientes (N)» plegado en los proyectos En curso y En pausa con pendientes (44 px); '
              'sin flecha en Terminados ni sin pendientes',
              vistos['Tablero con muchos'].get('resumen') == 'Pasos pendientes (7)' and vistos['Tablero con muchos'].get('abierto') is False
              and vistos['Tablero pausado'].get('resumen') == 'Pasos pendientes (1)' and vistos['Tablero pausado'].get('abierto') is False
              and vistos['Tablero con muchos'].get('altoResumen', 0) >= 44
              and vistos['Tablero terminado'].get('flecha') is False and vistos['Tablero todo hecho'].get('flecha') is False,
              json.dumps(vistos, ensure_ascii=False))

    # 2) Abierto: los 5 primeros en orden, la fecha, 44 px y el enlace al proyecto
    await nav.evaluar(f'document.querySelector(\'[data-pasos-tablero="{muchos}"] > summary\')?.click()')
    await nav.esperar(200)
    abierto = await leer('Tablero con muchos') or {}
    comprobar('Pasos en el tablero (M-06): abierto, los 5 primeros pendientes en orden (no el hecho), con casillas de 44 px y «Hecho: «…»»',
              abierto.get('filas') == [f'Hecho: «Pendiente {n}»' for n in range(1, 6)] and min(abierto.get('altos') or [0]) >= 44,
              json.dumps(abierto, ensure_ascii=False))
    comprobar('Pasos en el tablero (M-06): la fecha vencida en rojo con icono, la otra en azul; «Ver los 7 pendientes en el proyecto» lleva al proyecto',
              abierto.get('fechas', [None, None])[:3] == ['fecha-vencida+icono', 'fecha-tarea', '']
              and abierto.get('enlace') == {'texto': 'Ver los 7 pendientes en el proyecto', 'destino': f'#proyectos/{muchos}'},
              json.dumps(abierto, ensure_ascii=False))

    # 3) Un repintado no lo cierra
    await nav.evaluar('programarRepintado()')
    await nav.esperar(600)
    comprobar('Pasos en el tablero (M-06): un repintado no lo cierra', (await leer('Tablero con muchos') or {}).get('abierto') is True)

    # 4) Marcar uno: hecho, el aviso de siempre y, tras «Ahora no» en la línea del diario (paso c), el foco en la
    #    casilla que ocupa su sitio
    primero = next(p['id'] for p in await nav.evaluar(js_pasos(muchos)) if p['texto'] == 'Pendiente 1')
    await nav.evaluar(f'(c => {{ if (c) {{ c.focus(); c.click(); }} }})(document.querySelector(\'[data-paso-tablero="{primero}"]\'))')
    await nav.esperar(800)
    aviso = await nav.texto('#notificacion-texto')
    await nav.evaluar('document.querySelector(\'[data-accion="ahora-no-diario-tablero"]\')?.click()')
    await nav.esperar(800)
    tras_marcar = await leer('Tablero con muchos') or {}
    paso = await nav.evaluar(f'store.get("pasos", "{primero}")') or {}
    foco = await nav.evaluar('document.activeElement && document.activeElement.getAttribute("aria-label")')
    comprobar('Pasos en el tablero (M-06): marcar uno lo deja hecho con la fecha de hoy, sale «Paso hecho: «…».» y el foco pasa a la casilla que ocupa su sitio',
              paso.get('hecho') is True and paso.get('fechaHecho') == hoy and aviso == 'Paso hecho: «Pendiente 1».'
              and tras_marcar.get('resumen') == 'Pasos pendientes (6)' and tras_marcar.get('filas', [None])[0] == 'Hecho: «Pendiente 2»'
              and foco == 'Hecho: «Pendiente 2»', json.dumps([tras_marcar, aviso, foco], ensure_ascii=False))

    # 5) El último pendiente: pregunta si se termina; con «Todavía no», la flecha desaparece
    unico = (await nav.evaluar(js_pasos(pausado)))[0]['id']
    await nav.evaluar(f'document.querySelector(\'[data-pasos-tablero="{pausado}"] > summary\')?.click()')
    await nav.esperar(200)
    await nav.evaluar(f'(c => {{ if (c) {{ c.focus(); c.click(); }} }})(document.querySelector(\'[data-paso-tablero="{unico}"]\'))')
    await nav.esperar(700)
    await nav.evaluar('document.querySelector(\'[data-accion="ahora-no-diario-tablero"]\')?.click()')
    await nav.esperar(900)
    pregunta = await dialogo_abierto(nav)
    if pregunta:
        await nav.pulsar_opcion_dialogo(-1, 700)
    sin_flecha = await leer('Tablero pausado') or {}
    comprobar('Pasos en el tablero (M-06): el último pendiente pregunta si se termina el proyecto y, después, ya no hay flecha',
              pregunta is True and sin_flecha.get('flecha') is False, json.dumps([pregunta, sin_flecha], ensure_ascii=False))
    comprobar('Pasos en el tablero (M-06): sin errores de JavaScript', not nav.errores_js, str(nav.errores_js[:3]))
    for proyecto in [muchos, pausado, todo_hecho]:
        await nav.evaluar(f'cambiarEstadoProyecto("{proyecto}", "terminado")')


JS_LEER_DIARIO_TABLERO = '''(() => {
    const campo = document.querySelector("#diario-tablero-texto"), activo = document.activeElement;
    const fila = campo && campo.closest(".paso-tablero"), casilla = fila && fila.querySelector("input[data-paso-tablero]");
    const alto = (e) => e ? Math.round(e.getBoundingClientRect().height) : 0;
    return { linea: !!campo, bajoPaso: casilla ? casilla.getAttribute("aria-label") : null, marcada: !!casilla && casilla.checked && casilla.disabled,
      valor: campo ? campo.value : null, altos: campo ? [alto(campo), ...[...fila.querySelectorAll(".diario-tablero .boton")].map(alto)] : [],
      botones: fila ? [...fila.querySelectorAll(".diario-tablero .boton")].map(b => b.textContent.trim()) : [],
      guardarAzul: !!fila && !!fila.querySelector(".diario-tablero .boton-info[type=submit]") && !fila.querySelector(".diario-tablero .boton-primario"),
      esAreaDeTexto: !!campo && campo.tagName === "TEXTAREA", alto: alto(campo), sinCorte: !!campo && campo.scrollWidth <= campo.clientWidth,
      foco: activo ? (activo.id || activo.getAttribute("aria-label") || activo.dataset.claveFoco || activo.tagName) : null,
      aviso: document.querySelector("#notificacion").hidden ? null : document.querySelector("#notificacion-texto").textContent };
})()'''


async def probar_diario_desde_tablero(nav):
    """M-06, paso c: al marcar un paso en el tablero, el paso se queda en su sitio (marcado) con la línea del diario
    debajo, con el foco en su campo y lo propuesto («Hecho: …»); campo y botones de 44 px; un repintado no borra lo
    escrito. «Guardar» apunta la entrada y el foco va a la casilla que ocupa su sitio; «Ahora no» y Escape no apuntan
    nada; vacío no se guarda. Si era el último, primero el diario y después «¿Lo das por terminado?». Marcar otro con
    una línea abierta la contesta como «Ahora no»; «Deshacer» con la línea abierta la cierra."""
    hoy = await nav.evaluar('obtenerHoy()')
    proyecto = await crear_proyecto_de_prueba(nav, 'Diario en el tablero', hoy, [('Primero', False, None), ('Segundo', False, None), ('Tercero', False, None)])
    otro = await crear_proyecto_de_prueba(nav, 'Diario dos', hoy, [('Uno', False, None), ('Dos', False, None)])
    ids = {p['texto']: p['id'] for p in await nav.evaluar(js_pasos(proyecto)) + await nav.evaluar(js_pasos(otro))}
    entradas = lambda: nav.evaluar(f'store.list("diario").then(l => l.filter(e => e.proyectoId === "{proyecto}" || e.proyectoId === "{otro}").map(e => e.texto).sort())')
    leer = lambda: evaluar_o_nada(nav, JS_LEER_DIARIO_TABLERO)
    marcar = lambda texto: nav.evaluar(f'(c => {{ if (c) {{ c.focus(); c.click(); }} }})(document.querySelector(\'[data-paso-tablero="{ids[texto]}"]\')); 0')
    await abrir_subpestana_proyectos(nav, 'tablero', 700)
    for pid in (proyecto, otro):
        await nav.evaluar(f'document.querySelector(\'[data-pasos-tablero="{pid}"] > summary\')?.click(); 0')
    await nav.esperar(200)

    # 1) Al marcar: la línea bajo el paso, marcado, con el foco en el campo y lo propuesto; el aviso; 44 px
    await marcar('Primero')
    await nav.esperar(800)
    abierta = await leer() or {}
    hecho = await nav.evaluar(f'store.get("pasos", "{ids["Primero"]}").then(p => p.hecho)')
    comprobar('Diario en el tablero (M-06): al marcar, el paso se queda marcado en su sitio con la línea del diario debajo, el foco en el campo, '
              '«Hecho: Primero.» propuesto y el aviso «Paso hecho»',
              hecho is True and abierta.get('bajoPaso') == 'Hecho: «Primero»' and abierta.get('marcada') is True and abierta.get('foco') == 'diario-tablero-texto'
              and abierta.get('valor') == 'Hecho: Primero.' and abierta.get('aviso') == 'Paso hecho: «Primero».', json.dumps(abierta, ensure_ascii=False))
    comprobar('Diario en el tablero (M-06): el campo, «Guardar» y «Ahora no» miden 44 px; «Guardar» va en azul (el naranja es solo atención)',
              abierta.get('botones') == ['Guardar', 'Ahora no'] and len(abierta.get('altos', [])) == 3 and min(abierta['altos']) >= 44
              and abierta.get('guardarAzul') is True, json.dumps(abierta, ensure_ascii=False))

    # 1b) Un texto largo baja de línea y el campo crece con él (con un máximo); Mayús+Intro hace un salto de línea
    largo = 'Hecho: ' + 'un paso con un nombre muy largo que no cabe en una sola línea del campo, ' * 3
    await nav.evaluar(f'(c => {{ if (c) {{ c.value = {json.dumps(largo)}; c.dispatchEvent(new Event("input", {{ bubbles: true }})); }} }})(document.querySelector("#diario-tablero-texto")); 0')
    crecido = await leer() or {}
    await nav.evaluar('(c => { if (c) { c.value = "Primera línea"; c.focus(); c.setSelectionRange(c.value.length, c.value.length); } })(document.querySelector("#diario-tablero-texto")); 0')
    await nav.enviar('Input.dispatchKeyEvent', type='keyDown', key='Enter', code='Enter', windowsVirtualKeyCode=13, modifiers=8, text='\r')
    await nav.enviar('Input.dispatchKeyEvent', type='keyUp', key='Enter', code='Enter', windowsVirtualKeyCode=13, modifiers=8)
    await nav.esperar(300)
    con_salto = await leer() or {}
    comprobar('Diario en el tablero (M-06): el campo es un área de texto que baja de línea y crece con el texto (de 44 px a un máximo de 160), '
              'y Mayús+Intro hace un salto de línea sin guardar',
              crecido.get('esAreaDeTexto') is True and crecido.get('sinCorte') is True and 44 < crecido.get('alto', 0) <= 160
              and con_salto.get('linea') is True and con_salto.get('valor') == 'Primera línea\n' and await entradas() == [],
              json.dumps([crecido.get('alto'), crecido.get('sinCorte'), con_salto.get('valor')], ensure_ascii=False))

    # 2) Lo escrito sigue tras un repintado (por ejemplo, un cambio que llega del otro dispositivo)
    await nav.evaluar('(c => { if (c) { c.value = "Entrada escrita a mano"; c.dispatchEvent(new Event("input", { bubbles: true })); } })(document.querySelector("#diario-tablero-texto")); 0')
    await nav.evaluar('programarRepintado(); 0')
    await nav.esperar(600)
    repintada = await leer() or {}
    comprobar('Diario en el tablero (M-06): un repintado no borra lo escrito ni quita el foco del campo',
              repintada.get('valor') == 'Entrada escrita a mano' and repintada.get('foco') == 'diario-tablero-texto', json.dumps(repintada, ensure_ascii=False))

    # 3) Vacío no se guarda; «Guardar» apunta la entrada y el foco va a la casilla que ocupa su sitio
    await nav.evaluar('(f => { if (f) { f.elements.texto.value = "   "; f.requestSubmit(); } })(document.querySelector("[data-formulario=diario-tablero]")); 0')
    await nav.esperar(400)
    vacia = await leer() or {}
    # Intro (sin Mayús) guarda, como «Guardar»
    await nav.evaluar('(c => { if (c) { c.value = "Entrada escrita a mano"; c.focus(); } })(document.querySelector("#diario-tablero-texto")); 0')
    await nav.enviar('Input.dispatchKeyEvent', type='keyDown', key='Enter', code='Enter', windowsVirtualKeyCode=13, text='\r')
    await nav.enviar('Input.dispatchKeyEvent', type='keyUp', key='Enter', code='Enter', windowsVirtualKeyCode=13)
    await nav.esperar(900)
    guardada = await leer() or {}
    comprobar('Diario en el tablero (M-06): vacío no se guarda (la línea sigue); Intro guarda la entrada, el paso sale de la lista y el foco va a «Segundo»',
              vacia.get('linea') is True and guardada.get('linea') is False and await entradas() == ['Entrada escrita a mano']
              and guardada.get('foco') == 'Hecho: «Segundo»' and guardada.get('aviso') == 'Paso hecho y apuntado en el diario: «Primero».',
              json.dumps([vacia, guardada], ensure_ascii=False))

    # 4) «Ahora no» no apunta nada
    await marcar('Segundo')
    await nav.esperar(800)
    await nav.evaluar('document.querySelector(\'[data-accion="ahora-no-diario-tablero"]\')?.click(); 0')
    await nav.esperar(900)
    ahora_no = await leer() or {}
    comprobar('Diario en el tablero (M-06): «Ahora no» cierra la línea sin apuntar nada y el foco va a «Tercero»',
              ahora_no.get('linea') is False and await entradas() == ['Entrada escrita a mano'] and ahora_no.get('foco') == 'Hecho: «Tercero»',
              json.dumps(ahora_no, ensure_ascii=False))

    # 5) El último: Escape es «Ahora no» y, después, «¿Lo das por terminado?»; al terminarlo, el foco va a su nombre
    await marcar('Tercero')
    await nav.esperar(800)
    antes_de_contestar = await dialogo_abierto(nav)
    await nav.enviar('Input.dispatchKeyEvent', type='keyDown', key='Escape', code='Escape', windowsVirtualKeyCode=27)
    await nav.enviar('Input.dispatchKeyEvent', type='keyUp', key='Escape', code='Escape', windowsVirtualKeyCode=27)
    await nav.esperar(900)
    pregunta = await dialogo_abierto(nav)
    sin_linea = (await leer() or {}).get('linea')
    if pregunta:
        await nav.pulsar_opcion_dialogo(0, 700)     # «Terminar proyecto»
        if await dialogo_abierto(nav):
            await nav.pulsar_opcion_dialogo(-1, 700)  # Sin el paquete final
    estado = await nav.evaluar(f'store.get("proyectos", "{proyecto}").then(p => p.estado)')
    foco = await nav.evaluar('document.activeElement && document.activeElement.dataset.claveFoco')
    comprobar('Diario en el tablero (M-06): con el último, primero el diario (Escape = «Ahora no») y después «¿Lo das por terminado?»; '
              'al terminarlo, el foco va a su nombre',
              antes_de_contestar is False and pregunta is True and sin_linea is False and estado == 'terminado'
              and foco == f'proyecto-{proyecto}' and await entradas() == ['Entrada escrita a mano'],
              json.dumps([antes_de_contestar, pregunta, sin_linea, estado, foco], ensure_ascii=False))

    # 6) Marcar otro con una línea abierta la contesta como «Ahora no»; «Deshacer» con la línea abierta la cierra
    await marcar('Uno')
    await nav.esperar(800)
    await marcar('Dos')
    await nav.esperar(1000)
    segunda = await leer() or {}
    uno_hecho = await nav.evaluar(f'store.get("pasos", "{ids["Uno"]}").then(p => p.hecho)')
    comprobar('Diario en el tablero (M-06): marcar otro paso con una línea abierta la cierra como «Ahora no» (sin entrada) y abre la del nuevo',
              uno_hecho is True and segunda.get('bajoPaso') == 'Hecho: «Dos»' and await entradas() == ['Entrada escrita a mano'],
              json.dumps(segunda, ensure_ascii=False))
    await nav.evaluar('document.querySelector("#notificacion-accion")?.click(); 0')
    await nav.esperar(900)
    deshecha = await leer() or {}
    dos = await nav.evaluar(f'store.get("pasos", "{ids["Dos"]}").then(p => p.hecho)')
    comprobar('Diario en el tablero (M-06): «Deshacer» con la línea abierta la cierra, el paso vuelve a pendiente y el foco a su casilla',
              dos is False and deshecha.get('linea') is False and deshecha.get('foco') == 'Hecho: «Dos»', json.dumps(deshecha, ensure_ascii=False))

    # 7) En 390 px, al marcar un paso que está justo encima de la barra fija «Calendario y tareas» o justo debajo de la
    #    cabecera, el campo del diario recibe el foco y no queda tapado por la cabecera, la barra ni el aviso. Con un
    #    proyecto de tres pasos: con el último, «Ahora no» abriría «¿Lo das por terminado?»
    movil = await crear_proyecto_de_prueba(nav, 'Diario en 390', hoy, [('Paso con un nombre largo para el móvil', False, None),
                                                                        ('Otro paso', False, None), ('Tercer paso', False, None)])
    await nav.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
    await nav.evaluar('location.reload()')
    await nav.esperar(1500)
    tapado = []
    for donde in ('abajo', 'arriba'):
        medida = await evaluar_o_nada(nav, f'''(async () => {{
            const d = document.querySelector('[data-pasos-tablero="{movil}"]');
            if (!d) return null;
            if (!d.open) d.querySelector("summary").click();
            await new Promise(r => setTimeout(r, 300));
            const casilla = d.querySelector("input[data-paso-tablero]"), fila = casilla.closest("li").getBoundingClientRect();
            const barra = document.querySelector(".menu-principal").getBoundingClientRect(), cabecera = document.querySelector(".cabecera").getBoundingClientRect();
            window.scrollBy(0, fila.top - ({json.dumps(donde)} === "abajo" ? barra.top - fila.height - 4 : cabecera.bottom + 4));
            await new Promise(r => setTimeout(r, 300));
            casilla.focus({{ preventScroll: true }}); casilla.click();
            await new Promise(r => setTimeout(r, 1200));
            const campo = document.querySelector("#diario-tablero-texto"), aviso = document.querySelector("#notificacion");
            if (!campo) return {{ campo: false }};
            const c = campo.getBoundingClientRect(), techo = document.querySelector(".cabecera").getBoundingClientRect().bottom;
            const suelo = Math.min(document.querySelector(".menu-principal").getBoundingClientRect().top, aviso.hidden ? Infinity : aviso.getBoundingClientRect().top);
            const resultado = {{ foco: document.activeElement === campo, arriba: Math.round(c.top - techo), abajo: Math.round(suelo - c.bottom) }};
            document.querySelector('[data-accion="ahora-no-diario-tablero"]')?.click();
            await new Promise(r => setTimeout(r, 900));
            document.querySelector("#notificacion-accion")?.click();
            await new Promise(r => setTimeout(r, 900));
            return resultado;
        }})()''') or {}
        if not (medida.get('foco') is True and medida.get('arriba', -1) >= 0 and medida.get('abajo', -1) >= 0):
            tapado.append((donde, medida))
    await nav.enviar('Emulation.clearDeviceMetricsOverride')
    await nav.evaluar('location.reload()')
    await nav.esperar(1500)
    comprobar('Diario en el tablero (M-06): en 390 px, el campo del diario recibe el foco y no lo tapan la cabecera fija, la barra «Calendario y '
              'tareas» ni el aviso (con el paso abajo y arriba de la pantalla)', not tapado, json.dumps(tapado, ensure_ascii=False))
    comprobar('Diario en el tablero (M-06): sin errores de JavaScript', not nav.errores_js, str(nav.errores_js[:3]))
    for pid in (otro, movil):
        await nav.evaluar(f'cambiarEstadoProyecto("{pid}", "terminado")')



async def probar_deshacer_comun(nav):
    """M-06, paso d: un solo «Deshacer» para todo lo que sale de un clic que marca un paso, esté donde esté (tablero,
    página del proyecto, Hoy): el paso vuelve a pendiente, la entrada del diario guardada se borra por su id (si se
    cambió en otro dispositivo, no, y el aviso lo dice; si ya no está, sin error), un proyecto terminado vuelve a En
    curso (si sigue terminado) y se quita el «Todavía no». En la página del proyecto, primero el diario y después la
    pregunta, con el mismo aviso. El foco vuelve a la casilla del paso."""
    hoy = await nav.evaluar('obtenerHoy()')
    proyecto_de = lambda pid: nav.evaluar(f'store.get("proyectos", "{pid}").then(p => ({{ estado: p.estado, todaviaNo: p.todaviaNoTerminarConPaso ?? null }}))')
    paso_hecho = lambda pid: nav.evaluar(f'store.get("pasos", "{pid}").then(p => p.hecho)')
    entradas_de = lambda pid: nav.evaluar(f'store.list("diario").then(l => l.filter(e => e.proyectoId === "{pid}").map(e => e.texto).sort())')
    aviso = lambda: nav.evaluar('(n => n.hidden ? null : document.querySelector("#notificacion-texto").textContent)(document.querySelector("#notificacion"))')
    foco = lambda: nav.evaluar('document.activeElement && (document.activeElement.getAttribute("aria-label") || document.activeElement.dataset.claveFoco || document.activeElement.id)')

    async def marcar_en_tablero(pid, paso_id):
        await nav.evaluar(f'(d => {{ if (d && !d.open) d.querySelector("summary").click(); }})(document.querySelector(\'[data-pasos-tablero="{pid}"]\')); 0')
        await nav.esperar(200)
        await nav.evaluar(f'(c => {{ if (c) {{ c.focus(); c.click(); }} }})(document.querySelector(\'[data-paso-tablero="{paso_id}"]\')); 0')
        await nav.esperar(800)

    async def guardar_en_tablero(texto):
        await nav.evaluar(f'(f => {{ if (f) {{ f.elements.texto.value = {json.dumps(texto)}; f.requestSubmit(); }} }})(document.querySelector("[data-formulario=diario-tablero]")); 0')
        await nav.esperar(900)

    # 1) Tablero: marcar el único paso, guardar la entrada y terminar el proyecto; «Deshacer» lo devuelve todo
    unico = await crear_proyecto_de_prueba(nav, 'Deshacer en el tablero', hoy, [('Único del tablero', False, None)])
    paso_unico = (await nav.evaluar(js_pasos(unico)))[0]['id']
    await abrir_subpestana_proyectos(nav, 'tablero', 700)
    await marcar_en_tablero(unico, paso_unico)
    await guardar_en_tablero('Entrada que se deshace')
    await pulsar_si_existe(nav, '#dialogo-botones [data-indice="0"]', 700)    # «Terminar proyecto»
    await pulsar_si_existe(nav, '#dialogo-botones [data-indice="-1"]', 700)   # Sin el paquete final
    antes = [await aviso(), await proyecto_de(unico), await entradas_de(unico)]
    await pulsar_si_existe(nav, '#notificacion-accion', 1200)
    despues = [await aviso(), await proyecto_de(unico), await entradas_de(unico), await paso_hecho(paso_unico), await foco()]
    comprobar('Deshacer (M-06): en el tablero, tras guardar la entrada y terminar el proyecto, el aviso lo dice todo y «Deshacer» devuelve '
              'el paso a pendiente, borra la entrada y devuelve el proyecto a En curso; el foco, a la casilla del paso',
              antes[0] == 'Paso hecho y apuntado en el diario: «Único del tablero». Proyecto terminado.' and antes[1].get('estado') == 'terminado'
              and antes[2] == ['Entrada que se deshace'] and despues[1].get('estado') == 'en-curso' and despues[2] == [] and despues[3] is False
              and 'Se ha borrado la entrada del diario.' in (despues[0] or '') and 'vuelve a estar en curso' in (despues[0] or '')
              and despues[4] == 'Hecho: «Único del tablero»', json.dumps([antes, despues], ensure_ascii=False))

    # 2) «Todavía no»: «Deshacer» quita esa marca y, al marcarlo otra vez, vuelve a preguntar
    await marcar_en_tablero(unico, paso_unico)
    await pulsar_si_existe(nav, '[data-accion="ahora-no-diario-tablero"]', 900)
    await pulsar_si_existe(nav, '#dialogo-botones [data-indice="-1"]', 700)   # «Todavía no»
    marcado = await proyecto_de(unico)
    await pulsar_si_existe(nav, '#notificacion-accion', 1200)
    quitado = await proyecto_de(unico)
    await marcar_en_tablero(unico, paso_unico)
    await pulsar_si_existe(nav, '[data-accion="ahora-no-diario-tablero"]', 900)
    otra_vez = await dialogo_abierto(nav)
    await pulsar_si_existe(nav, '#dialogo-botones [data-indice="-1"]', 700)
    await pulsar_si_existe(nav, '#notificacion-accion', 1200)
    comprobar('Deshacer (M-06): tras «Todavía no», «Deshacer» quita esa marca y, al marcar otra vez el paso, vuelve a preguntar',
              marcado.get('todaviaNo') == paso_unico and quitado.get('todaviaNo') is None and otra_vez is True,
              json.dumps([marcado, quitado, otra_vez], ensure_ascii=False))

    # 3) La entrada cambiada en otro dispositivo no se borra (y se dice); si ya no está, sin error
    dos = await crear_proyecto_de_prueba(nav, 'Deshacer con otro dispositivo', hoy, [('Primero del otro', False, None), ('Segundo del otro', False, None)])
    primero = next(p['id'] for p in await nav.evaluar(js_pasos(dos)) if p['texto'] == 'Primero del otro')
    await nav.evaluar('programarRepintado(); 0')
    await nav.esperar(600)
    await marcar_en_tablero(dos, primero)
    await guardar_en_tablero('Entrada original')
    await nav.evaluar(f'store.list("diario").then(l => l.find(e => e.proyectoId === "{dos}")).then(e => e && store.update("diario", e.id, {{ texto: "Cambiada en el otro" }}))')
    await pulsar_si_existe(nav, '#notificacion-accion', 1200)
    cambiada = [await aviso(), await entradas_de(dos), await paso_hecho(primero)]
    await nav.evaluar(f'store.list("diario").then(l => Promise.all(l.filter(e => e.proyectoId === "{dos}").map(e => store.remove("diario", e.id))))')
    await marcar_en_tablero(dos, primero)
    await guardar_en_tablero('Entrada que borra el otro')
    await nav.evaluar(f'store.list("diario").then(l => Promise.all(l.filter(e => e.proyectoId === "{dos}").map(e => store.remove("diario", e.id))))')
    await pulsar_si_existe(nav, '#notificacion-accion', 1200)
    ya_borrada = [await aviso(), await entradas_de(dos), await paso_hecho(primero)]
    comprobar('Deshacer (M-06): si la entrada se cambió en otro dispositivo no se borra y el aviso lo dice; si ya se borró, sin error; '
              'el paso vuelve a pendiente en los dos casos',
              'La entrada del diario se ha cambiado en otro dispositivo: no la he borrado.' in (cambiada[0] or '') and cambiada[1] == ['Cambiada en el otro']
              and cambiada[2] is False and ya_borrada[0] == '«Primero del otro» vuelve a estar pendiente.' and ya_borrada[1] == [] and ya_borrada[2] is False,
              json.dumps([cambiada, ya_borrada], ensure_ascii=False))

    # 4) Página del proyecto: primero el diario y después la pregunta, con el mismo aviso y el mismo «Deshacer»
    pagina = await crear_proyecto_de_prueba(nav, 'Deshacer en la página', hoy, [('Único de la página', False, None)])
    paso_pagina = (await nav.evaluar(js_pasos(pagina)))[0]['id']
    await nav.evaluar(f'location.hash = "#proyectos/{pagina}"')
    await nav.esperar(700)
    await pulsar_si_existe(nav, f'[data-paso-marcar="{paso_pagina}"]', 800)
    primero_diario = [await nav.se_ve('#linea-diario'), not await dialogo_abierto(nav), await aviso()]
    await nav.evaluar('(f => { if (f) { f.elements.texto.value = "Entrada de la página"; f.requestSubmit(); } })(document.querySelector("[data-formulario=propuesta-diario]")); 0')
    await nav.esperar(900)
    luego_pregunta = await dialogo_abierto(nav)
    await pulsar_si_existe(nav, '#dialogo-botones [data-indice="0"]', 700)
    await pulsar_si_existe(nav, '#dialogo-botones [data-indice="-1"]', 700)
    terminado = [await aviso(), await proyecto_de(pagina)]
    await pulsar_si_existe(nav, '#notificacion-accion', 1200)
    deshecho = [await proyecto_de(pagina), await entradas_de(pagina), await paso_hecho(paso_pagina), await foco()]
    comprobar('Deshacer (M-06): en la página del proyecto, primero la línea del diario (con «Paso hecho») y después la pregunta de terminar',
              primero_diario == [True, True, 'Paso hecho: «Único de la página».'] and luego_pregunta is True, json.dumps([primero_diario, luego_pregunta], ensure_ascii=False))
    comprobar('Deshacer (M-06): en la página del proyecto, el mismo aviso y el mismo «Deshacer» (paso, entrada y estado); el foco, a su casilla',
              terminado[0] == 'Paso hecho y apuntado en el diario: «Único de la página». Proyecto terminado.' and terminado[1].get('estado') == 'terminado'
              and deshecho[0].get('estado') == 'en-curso' and deshecho[1] == [] and deshecho[2] is False and deshecho[3] == f'marcar-{paso_pagina}',
              json.dumps([terminado, deshecho], ensure_ascii=False))

    # 5) Hoy: el mismo «Deshacer» (sin diario) devuelve también el proyecto a En curso; si en otro dispositivo se le cambió
    #    el estado, no se toca
    desde_hoy = await crear_proyecto_de_prueba(nav, 'Deshacer desde Hoy', hoy, [('Paso de Hoy para deshacer', False, hoy)])
    paso_hoy = (await nav.evaluar(js_pasos(desde_hoy)))[0]['id']
    await nav.evaluar('location.hash = "#hoy/ahora"')
    await nav.esperar(700)
    await elegir_para_hoy(nav, 'paso:' + paso_hoy)
    await pulsar_si_existe(nav, f'[data-lista=para-hoy] [data-paso-id="{paso_hoy}"]', 800)
    await pulsar_si_existe(nav, '#dialogo-botones [data-indice="0"]', 700)
    await pulsar_si_existe(nav, '#dialogo-botones [data-indice="-1"]', 700)
    await pulsar_si_existe(nav, '#notificacion-accion', 1200)
    hoy_deshecho = [await proyecto_de(desde_hoy), await paso_hecho(paso_hoy)]
    await nav.evaluar('location.hash = "#hoy/ahora"; 0')
    await nav.esperar(600)
    await pulsar_si_existe(nav, f'[data-lista=para-hoy] [data-paso-id="{paso_hoy}"]', 800)
    await pulsar_si_existe(nav, '#dialogo-botones [data-indice="0"]', 700)
    await pulsar_si_existe(nav, '#dialogo-botones [data-indice="-1"]', 700)
    await nav.evaluar(f'store.update("proyectos", "{desde_hoy}", {{ estado: "en-pausa" }})')
    await pulsar_si_existe(nav, '#notificacion-accion', 1200)
    otro_estado = await proyecto_de(desde_hoy)
    comprobar('Deshacer (M-06): desde Hoy, el mismo «Deshacer» devuelve el paso a pendiente y el proyecto a En curso; si en otro dispositivo '
              'se le cambió el estado, no se toca',
              hoy_deshecho[0].get('estado') == 'en-curso' and hoy_deshecho[1] is False and otro_estado.get('estado') == 'en-pausa',
              json.dumps([hoy_deshecho, otro_estado], ensure_ascii=False))
    comprobar('Deshacer (M-06): sin errores de JavaScript', not nav.errores_js, str(nav.errores_js[:3]))
    for pid in (unico, dos, pagina, desde_hoy):
        await nav.evaluar(f'cambiarEstadoProyecto("{pid}", "terminado")')


JS_LEER_LINEA_PAGINA = '''(() => {
    const campo = document.querySelector("#linea-diario"), activo = document.activeElement;
    const caja = campo && campo.closest(".propuesta-diario");
    const alto = (e) => e ? Math.round(e.getBoundingClientRect().height) : 0;
    return { linea: !!campo, esAreaDeTexto: !!campo && campo.tagName === "TEXTAREA", valor: campo ? campo.value : null,
      alto: alto(campo), sinCorte: !!campo && campo.scrollWidth <= campo.clientWidth,
      botones: caja ? [...caja.querySelectorAll(".boton")].map(b => b.textContent.trim()) : [],
      altosBotones: caja ? [...caja.querySelectorAll(".boton")].map(alto) : [],
      anadirAzul: !!caja && !!caja.querySelector(".boton-info[type=submit]") && !caja.querySelector(".boton-primario"),
      redimensionable: campo ? getComputedStyle(campo).resize : null,
      foco: activo ? (activo.id || activo.dataset.claveFoco || activo.tagName) : null };
})()'''


async def probar_linea_diario_pagina(nav):
    """M-06, ajuste tras el paso d: la línea del diario de la página del proyecto es como la del tablero (el mismo
    código): un área de texto que baja de línea y crece con el texto (de 44 a 160 px), «Añadir al diario» en azul, 44
    px, Mayús+Intro hace un salto de línea, Intro guarda, Escape es «Ahora no» y un repintado no borra lo escrito."""
    hoy = await nav.evaluar('obtenerHoy()')
    proyecto = await crear_proyecto_de_prueba(nav, 'Línea en la página', hoy, [('Primer paso de la página', False, None),
        ('Segundo paso de la página', False, None), ('Tercer paso de la página', False, None)])
    ids = {p['texto']: p['id'] for p in await nav.evaluar(js_pasos(proyecto))}
    entradas = lambda: nav.evaluar(f'store.list("diario").then(l => l.filter(e => e.proyectoId === "{proyecto}").map(e => e.texto).sort())')
    leer = lambda: evaluar_o_nada(nav, JS_LEER_LINEA_PAGINA)
    tecla = lambda **extra: nav.enviar('Input.dispatchKeyEvent', **extra)
    await nav.evaluar(f'location.hash = "#proyectos/{proyecto}"')
    await nav.esperar(700)

    # 1) Al marcar: el área de texto con lo propuesto y el foco; «Añadir al diario» en azul; 44 px
    await pulsar_si_existe(nav, f'[data-paso-marcar="{ids["Primer paso de la página"]}"]', 800)
    abierta = await leer() or {}
    comprobar('Línea del diario en la página (M-06): es un área de texto con lo propuesto y el foco; «Añadir al diario» en azul; todo de 44 px',
              abierta.get('esAreaDeTexto') is True and abierta.get('valor') == 'Hecho: Primer paso de la página.' and abierta.get('foco') == 'linea-diario'
              and abierta.get('anadirAzul') is True and abierta.get('botones') == ['Añadir al diario', 'Ahora no']
              and abierta.get('alto', 0) >= 44 and min(abierta.get('altosBotones') or [0]) >= 44, json.dumps(abierta, ensure_ascii=False))

    # 2) Crece con un texto largo (sin cortarlo) y lo escrito sigue tras un repintado
    largo = 'Hecho: ' + 'una entrada larga para el diario que no cabe en una sola línea del campo, ' * 3
    await nav.evaluar(f'(c => {{ if (c) {{ c.value = {json.dumps(largo)}; c.dispatchEvent(new Event("input", {{ bubbles: true }})); }} }})(document.querySelector("#linea-diario")); 0')
    await nav.evaluar('programarRepintado(); 0')
    await nav.esperar(700)
    crecida = await leer() or {}
    comprobar('Línea del diario en la página (M-06): crece con un texto largo (de 44 a 160 px, sin cortarlo) y un repintado no lo borra',
              crecida.get('valor') == largo and crecida.get('sinCorte') is True and 44 < crecida.get('alto', 0) <= 160,
              json.dumps([crecida.get('alto'), crecida.get('sinCorte'), crecida.get('valor') == largo], ensure_ascii=False))

    # 3) Mayús+Intro hace un salto de línea; Intro guarda
    await nav.evaluar('(c => { if (c) { c.value = "Primera línea"; c.focus(); c.setSelectionRange(c.value.length, c.value.length); } })(document.querySelector("#linea-diario")); 0')
    await tecla(type='keyDown', key='Enter', code='Enter', windowsVirtualKeyCode=13, modifiers=8, text='\r')
    await tecla(type='keyUp', key='Enter', code='Enter', windowsVirtualKeyCode=13, modifiers=8)
    await nav.esperar(300)
    con_salto = await leer() or {}
    await tecla(type='keyDown', key='Enter', code='Enter', windowsVirtualKeyCode=13, text='\r')
    await tecla(type='keyUp', key='Enter', code='Enter', windowsVirtualKeyCode=13)
    await nav.esperar(900)
    guardada = await leer() or {}
    comprobar('Línea del diario en la página (M-06): Mayús+Intro hace un salto de línea sin guardar; Intro guarda la entrada',
              con_salto.get('linea') is True and con_salto.get('valor') == 'Primera línea\n' and guardada.get('linea') is False
              and await entradas() == ['Primera línea'], json.dumps([con_salto.get('valor'), guardada.get('linea')], ensure_ascii=False))

    # 4) Escape es «Ahora no»: cierra la línea sin apuntar nada
    await pulsar_si_existe(nav, f'[data-paso-marcar="{ids["Segundo paso de la página"]}"]', 800)
    abierta_otra = (await leer() or {}).get('linea')
    await nav.evaluar('document.querySelector("#linea-diario")?.focus(); 0')
    await tecla(type='keyDown', key='Escape', code='Escape', windowsVirtualKeyCode=27)
    await tecla(type='keyUp', key='Escape', code='Escape', windowsVirtualKeyCode=27)
    await nav.esperar(900)
    cerrada = await leer() or {}
    comprobar('Línea del diario en la página (M-06): Escape es «Ahora no» (cierra la línea sin apuntar nada)',
              abierta_otra is True and cerrada.get('linea') is False and await entradas() == ['Primera línea'], json.dumps(cerrada, ensure_ascii=False))
    # 5) Sin el asa de cambiar el tamaño, en la página y en el tablero (crece solo)
    asas = [abierta.get('redimensionable')]
    await abrir_subpestana_proyectos(nav, 'tablero', 700)
    await nav.evaluar(f'(d => {{ if (d && !d.open) d.querySelector("summary").click(); }})(document.querySelector(\'[data-pasos-tablero="{proyecto}"]\')); 0')
    await nav.esperar(200)
    await nav.evaluar(f'(c => {{ if (c) {{ c.focus(); c.click(); }} }})(document.querySelector(\'[data-paso-tablero="{ids["Tercer paso de la página"]}"]\')); 0')
    await nav.esperar(800)
    asas.append(await nav.evaluar('(c => c ? getComputedStyle(c).resize : null)(document.querySelector("#diario-tablero-texto"))'))
    await pulsar_si_existe(nav, '[data-accion="ahora-no-diario-tablero"]', 900)
    await pulsar_si_existe(nav, '#dialogo-botones [data-indice="-1"]', 700)
    comprobar('Línea del diario (M-06): el campo no tiene el asa de cambiar el tamaño (crece solo), ni en la página ni en el tablero',
              asas == ['none', 'none'], str(asas))
    comprobar('Línea del diario en la página (M-06): sin errores de JavaScript', not nav.errores_js, str(nav.errores_js[:3]))
    await nav.evaluar(f'cambiarEstadoProyecto("{proyecto}", "terminado")')


# M-08: conector de Google Calendar simulado, dentro de la misma pestaña (no hay llamadas reales a Google). Tres
# calendarios inventados: el principal, el de Canvas y «Panel de tareas». Apunta cada llamada; escribir fuera de «Panel
# de tareas» va a «violaciones». A voluntad: fallo = { herramienta, code } y quitarAntesDeBorrar (el evento desaparece
# justo antes de delete_event, como si otro dispositivo se adelantara: el conector da not_found).
CALENDARIO_PANEL_BORRAR = 'panel-falso@group.calendar.test'
JS_CONECTOR_BORRAR_PASO = '''
(() => {
  const PANEL = '%s', PRINCIPAL = 'persona@falsa.test', CANVAS = 'canvas-falso@import.calendar.test';
  const respuesta = (p) => ({ content: [{ type: 'text', text: JSON.stringify(p) }], payload: p });
  const error = (code) => { const e = new Error(code); e.code = code; return e; };
  const fechaDe = (inicio) => (inicio && (inicio.date || String(inicio.dateTime || '').slice(0, 10))) || '';
  const c = window.__calBorrar = { PANEL, PRINCIPAL, CANVAS, llamadas: [], violaciones: [], fallo: null, quitarAntesDeBorrar: false,
    calendarios: [{ id: PRINCIPAL, summary: PRINCIPAL }, { id: CANVAS, summary: 'Calendario (Canvas) Persona Falsa' }, { id: PANEL, summary: 'Panel de tareas' }],
    eventos: { [PANEL]: [], [PRINCIPAL]: [], [CANVAS]: [] }, siguiente: 1 };
  c.poner = (calendario, descripcion, fecha) => { const e = { id: 'ev-' + c.siguiente++, summary: 'Evento falso', description: descripcion,
    start: { date: fecha }, end: { date: sumarDias(fecha, 1) }, status: 'confirmed' }; c.eventos[calendario].push(e); return e.id; };
  c.ids = (calendario) => c.eventos[calendario].map((e) => e.id);
  c.borrados = () => c.llamadas.filter((l) => l.herramienta === 'delete_event');
  c.mcp = { async callTool(servidor, herramienta, entrada) {
    c.llamadas.push({ servidor, herramienta, entrada: JSON.parse(JSON.stringify(entrada || {})) });
    if (c.fallo && c.fallo.herramienta === herramienta) throw error(c.fallo.code);
    const calendario = (entrada && entrada.calendarId) || PRINCIPAL;
    if (['create_event', 'update_event', 'delete_event'].includes(herramienta) && calendario !== PANEL) c.violaciones.push({ herramienta, calendario });
    if (herramienta === 'list_calendars') return respuesta({ calendars: c.calendarios });
    const eventos = c.eventos[calendario] || [];
    if (herramienta === 'list_events') {
      const desde = String(entrada.startTime || '').slice(0, 10), hasta = String(entrada.endTime || '').slice(0, 10);
      const dentro = eventos.filter((e) => fechaDe(e.start) >= desde && fechaDe(e.start) < hasta);
      return respuesta(dentro.length ? { events: dentro } : {});
    }
    if (herramienta === 'delete_event') {
      if (c.quitarAntesDeBorrar) c.eventos[calendario] = eventos.filter((e) => e.id !== entrada.eventId);
      if (!c.eventos[calendario].some((e) => e.id === entrada.eventId)) throw error('not_found');
      c.eventos[calendario] = c.eventos[calendario].filter((e) => e.id !== entrada.eventId);
      return respuesta({ id: entrada.eventId, status: 'cancelled' });
    }
    throw new Error('herramienta no esperada: ' + herramienta);
  } };
  fuentes.poner(crearFuentesClaude(c.mcp));
})();
0''' % CALENDARIO_PANEL_BORRAR


async def probar_borrar_evento_al_completar(nav):
    """M-08: al completar un paso con fecha, su evento del calendario «Panel de tareas» se borra cuando ya no se puede
    deshacer: su aviso se ha ido sin «Deshacer» (por tiempo, con la × o porque lo sustituye otro aviso) y ya se han
    contestado la línea del diario y la pregunta de terminar. Solo en «Panel de tareas» y solo el evento con la marca
    exacta panel-tareas:paso:<id>. Con «Deshacer», nada. Nada si otro dispositivo sincroniza, sin conector, si el paso
    se desmarcó, sin fecha o En pausa. Si falla, sin aviso. En el tablero, la página del proyecto, Hoy y el cajón.
    Con un conector simulado: no hay llamadas reales a Google."""
    hoy = await nav.evaluar('obtenerHoy()')
    manana = await nav.evaluar('sumarDias(obtenerHoy(), 1)')
    segundos_antes = await nav.evaluar('valorAjuste("segundosDeshacer")')
    await nav.evaluar('cerrarNotificacion(); 0')
    await nav.evaluar(JS_CONECTOR_BORRAR_PASO)
    cal = lambda expresion: evaluar_o_nada(nav, f'(c => {expresion})(window.__calBorrar)')
    aviso = lambda: nav.evaluar('(n => n.hidden ? null : document.querySelector("#notificacion-texto").textContent)(document.querySelector("#notificacion"))')
    cerrar_con_x = lambda: pulsar_si_existe(nav, '#notificacion-cerrar', 800)
    marca = lambda paso_id: f'panel-tareas:paso:{paso_id}'

    async def proyecto_con_pasos(nombre, pasos):
        pid = await crear_proyecto_de_prueba(nav, nombre, hoy, pasos)
        return pid, {p['texto']: p['id'] for p in await nav.evaluar(js_pasos(pid))}

    async def marcar_en_tablero(pid, paso_id):
        await abrir_subpestana_proyectos(nav, 'tablero', 700)
        await nav.evaluar(f'(d => {{ if (d && !d.open) d.querySelector("summary").click(); }})(document.querySelector(\'[data-pasos-tablero="{pid}"]\')); 0')
        await nav.esperar(200)
        await nav.evaluar(f'(c => {{ if (c) {{ c.focus(); c.click(); }} }})(document.querySelector(\'[data-paso-tablero="{paso_id}"]\')); 0')
        await nav.esperar(800)

    async def limpiar_llamadas():
        await cal('{ c.llamadas = []; c.violaciones = []; c.fallo = null; c.quitarAntesDeBorrar = false; return 0; }')

    # 1) Tablero, «Guardar»: el aviso vuelve a salir (el mismo) y no se borra nada mientras se ve; con la × se borra
    #    solo el evento con la marca exacta, solo en «Panel de tareas»
    pid1, pasos1 = await proyecto_con_pasos('Borrar al completar', [('Paso con evento', False, manana), ('Paso que se queda', False, manana)])
    p1, p_queda = pasos1['Paso con evento'], pasos1['Paso que se queda']
    suyo = await cal(f'c.poner(c.PANEL, "Notas\\n{marca(p1)}", "{manana}")')
    ajeno_mismo_dia = await cal(f'c.poner(c.PANEL, "Sin marca, mismo día", "{manana}")')
    otro_paso = await cal(f'c.poner(c.PANEL, "{marca(p_queda)}", "{manana}")')
    parecido = await cal(f'c.poner(c.PANEL, "{marca(p1)}-otro", "{manana}")')
    en_principal = await cal(f'c.poner(c.PRINCIPAL, "{marca(p1)}", "{manana}")')
    await limpiar_llamadas()
    await marcar_en_tablero(pid1, p1)
    await nav.evaluar('(f => { if (f) { f.elements.texto.value = "Hecho y apuntado"; f.requestSubmit(); } })(document.querySelector("[data-formulario=diario-tablero]")); 0')
    await nav.esperar(900)
    visible = [await aviso(), await cal('c.borrados().length')]
    await cerrar_con_x()
    borrados = await cal('c.borrados()') or []
    comprobar('Borrar evento (M-08): en el tablero, mientras se ve el aviso (también al volver a salir tras «Guardar») no se borra nada',
              (visible[0] or '').startswith('Paso hecho y apuntado en el diario') and visible[1] == 0, str(visible))
    comprobar('Borrar evento (M-08): al cerrarlo con la ×, se borra solo el evento con la marca exacta panel-tareas:paso:<id>, solo en «Panel de tareas»',
              [b['entrada'].get('eventId') for b in borrados] == [suyo] and all(b['entrada'].get('calendarId') == CALENDARIO_PANEL_BORRAR for b in borrados)
              and await cal('c.ids(c.PANEL)') == [ajeno_mismo_dia, otro_paso, parecido] and await cal('c.ids(c.PRINCIPAL)') == [en_principal]
              and await cal('c.violaciones') == [], json.dumps([borrados, await cal('c.ids(c.PANEL)')], ensure_ascii=False))
    ajustes = await nav.evaluar('leerAjustes()') or {}
    lecturas = [(l['entrada'].get('calendarId'), l['entrada'].get('startTime'), l['entrada'].get('endTime'))
                for l in await cal('c.llamadas.filter((l) => l.herramienta === "list_events")') or []]
    pasado_manana = await nav.evaluar('sumarDias(obtenerHoy(), 3)')
    comprobar('Borrar evento (M-08): lee solo «Panel de tareas», del día anterior al siguiente a la fecha del paso, y deja quitada la marca de «ocupado»',
              lecturas == [(CALENDARIO_PANEL_BORRAR, f'{hoy}T00:00:00', f'{pasado_manana}T00:00:00')]
              and not ajustes.get('calendarioPanelOcupadoHasta'), str([lecturas, ajustes.get('calendarioPanelOcupadoHasta')]))

    # 2) «Deshacer»: no se llama a delete_event (ni al irse después otro aviso)
    await nav.evaluar(f'store.update("pasos", "{p1}", {{ hecho: false, fechaHecho: null }})')
    suyo2 = await cal(f'c.poner(c.PANEL, "{marca(p1)}", "{manana}")')
    await limpiar_llamadas()
    await marcar_en_tablero(pid1, p1)
    await pulsar_si_existe(nav, '#notificacion-accion', 1200)
    await nav.evaluar('mostrarNotificacion("Otro aviso cualquiera"); 0')
    await nav.esperar(300)
    await cerrar_con_x()
    comprobar('Borrar evento (M-08): con «Deshacer» NO se borra nada (ni se llama a delete_event) y el evento sigue',
              await cal('c.borrados().length') == 0 and suyo2 in (await cal('c.ids(c.PANEL)') or [])
              and await nav.evaluar(f'store.get("pasos", "{p1}").then(p => p.hecho)') is False, str(await cal('c.llamadas.map((l) => l.herramienta)')))
    await pulsar_si_existe(nav, '[data-accion="ahora-no-diario-tablero"]', 900)

    # 3) Página del proyecto: con la línea del diario abierta, el aviso se va (×) y no se borra; al contestar
    #    «Ahora no», se borra. El último paso, con «Terminar proyecto»: también se borra
    pid3, pasos3 = await proyecto_con_pasos('Borrar desde la página', [('Paso de la página', False, manana)])
    p3 = pasos3['Paso de la página']
    suyo3 = await cal(f'c.poner(c.PANEL, "{marca(p3)}", "{manana}")')
    await limpiar_llamadas()
    await nav.evaluar(f'location.hash = "#proyectos/{pid3}"')
    await nav.esperar(700)
    await pulsar_si_existe(nav, f'[data-paso-marcar="{p3}"]', 800)
    await cerrar_con_x()
    esperando = await cal('c.borrados().length')
    await pulsar_si_existe(nav, '[data-accion="descartar-propuesta-diario"]', 900)
    await pulsar_si_existe(nav, '#dialogo-botones [data-indice="0"]', 700)    # «Terminar proyecto»
    await pulsar_si_existe(nav, '#dialogo-botones [data-indice="-1"]', 700)   # Sin el paquete final
    con_aviso = await aviso()
    await cerrar_con_x()
    comprobar('Borrar evento (M-08): en la página, si el aviso se va con la línea del diario abierta, espera; tras contestar y '
              'terminar el proyecto, al irse el aviso se borra',
              esperando == 0 and 'Proyecto terminado' in (con_aviso or '') and [b['entrada'].get('eventId') for b in await cal('c.borrados()') or []] == [suyo3]
              and suyo3 not in (await cal('c.ids(c.PANEL)') or ['x']), json.dumps([esperando, con_aviso], ensure_ascii=False))

    # 4) Hoy: el aviso se va solo, por tiempo
    pid4, pasos4 = await proyecto_con_pasos('Borrar desde Hoy', [('Paso para hoy', False, hoy), ('Otro paso de hoy', False, hoy),
        ('Paso sin fecha que queda', False, None)])
    p4 = pasos4['Paso para hoy']
    suyo4 = await cal(f'c.poner(c.PANEL, "{marca(p4)}", "{hoy}")')
    await nav.evaluar('guardarValoresAjustes({ segundosDeshacer: 5 })')
    await limpiar_llamadas()
    await nav.evaluar('location.hash = "#hoy/ahora"')
    await nav.esperar(700)
    await elegir_para_hoy(nav, 'paso:' + p4)
    await pulsar_si_existe(nav, f'#contenido [data-paso-id="{p4}"]', 800)
    antes_de_tiempo = await cal('c.borrados().length')
    await nav.evaluar('document.activeElement && document.activeElement.blur(); 0')
    await nav.esperar(6000)
    comprobar('Borrar evento (M-08): en Hoy, cuando el aviso se va solo (por tiempo), se borra el evento del paso',
              antes_de_tiempo == 0 and await aviso() is None and [b['entrada'].get('eventId') for b in await cal('c.borrados()') or []] == [suyo4],
              str([antes_de_tiempo, await cal('c.borrados()')]))
    await nav.evaluar(f'guardarValoresAjustes({{ segundosDeshacer: {segundos_antes} }})')

    # 5) Cajón (la misma función que Hoy): otro aviso lo sustituye y se borra
    p5 = pasos4['Otro paso de hoy']
    suyo5 = await cal(f'c.poner(c.PANEL, "{marca(p5)}", "{hoy}")')
    await limpiar_llamadas()
    await nav.evaluar(f'marcarPasoConAviso("{p5}")')
    await nav.esperar(300)
    await nav.evaluar('mostrarNotificacion("Un aviso que lo sustituye"); 0')
    await nav.esperar(800)
    comprobar('Borrar evento (M-08): en el cajón, cuando otro aviso lo sustituye, se borra el evento del paso',
              [b['entrada'].get('eventId') for b in await cal('c.borrados()') or []] == [suyo5], str(await cal('c.borrados()')))
    await cerrar_con_x()

    # 6) Lo que no borra: sin fecha, En pausa, el paso desmarcado antes (en otro dispositivo), otro dispositivo
    #    sincronizando y sin conector
    pid6, pasos6 = await proyecto_con_pasos('Sin borrar', [('Sin fecha', False, None), ('Desmarcado en el otro', False, manana),
        ('Con otro sincronizando', False, manana), ('Sin conector', False, manana), ('Para pausar', False, manana)])
    for texto in ('Desmarcado en el otro', 'Con otro sincronizando', 'Sin conector', 'Para pausar'):
        await cal(f'c.poner(c.PANEL, "{marca(pasos6[texto])}", "{manana}")')
    await limpiar_llamadas()
    await nav.evaluar(f'marcarPasoConAviso("{pasos6["Sin fecha"]}")')
    await cerrar_con_x()
    await nav.evaluar(f'marcarPasoConAviso("{pasos6["Desmarcado en el otro"]}")')
    await nav.evaluar(f'store.update("pasos", "{pasos6["Desmarcado en el otro"]}", {{ hecho: false, fechaHecho: null }})')
    await cerrar_con_x()
    await nav.evaluar('guardarAjuste({ calendarioPanelOcupadoHasta: new Date(Date.now() + 60000).toISOString() })')
    await nav.evaluar(f'marcarPasoConAviso("{pasos6["Con otro sincronizando"]}")')
    await cerrar_con_x()
    ocupado_sigue = await nav.evaluar('leerAjustes().then(a => Boolean(a.calendarioPanelOcupadoHasta))')
    await nav.evaluar('guardarAjuste({ calendarioPanelOcupadoHasta: null })')
    llamadas_hasta_aqui = await cal('c.llamadas.length')
    await nav.evaluar('fuentes.poner(fuentesManuales); 0')
    await nav.evaluar(f'marcarPasoConAviso("{pasos6["Sin conector"]}")')
    await cerrar_con_x()
    await nav.evaluar('fuentes.poner(crearFuentesClaude(window.__calBorrar.mcp)); 0')
    await nav.evaluar(f'cambiarEstadoProyecto("{pid6}", "en-pausa")')
    await nav.evaluar(f'marcarPasoConAviso("{pasos6["Para pausar"]}")')
    await cerrar_con_x()
    comprobar('Borrar evento (M-08): no se llama a Google sin fecha, con el paso desmarcado en otro dispositivo, con otro dispositivo '
              'sincronizando (su marca de «ocupado» sigue), sin conector ni en un proyecto En pausa',
              llamadas_hasta_aqui == 0 and await cal('c.llamadas.length') == 0 and ocupado_sigue is True and len(await cal('c.ids(c.PANEL)') or []) >= 4,
              str([llamadas_hasta_aqui, await cal('c.llamadas.map((l) => l.herramienta)')]))

    # 7) Si Google falla: sin aviso y sin error de JavaScript (el evento sigue; lo borra la sincronización de siempre).
    #    Si otro dispositivo lo borró justo antes (not_found), no es un fallo
    pid7, pasos7 = await proyecto_con_pasos('Google falla', [('Falla al borrar', False, manana), ('Ya borrado en el otro', False, manana),
        ('Paso que queda', False, None)])
    suyo7 = await cal(f'c.poner(c.PANEL, "{marca(pasos7["Falla al borrar"])}", "{manana}")')
    await cal(f'c.poner(c.PANEL, "{marca(pasos7["Ya borrado en el otro"])}", "{manana}")')
    await limpiar_llamadas()
    await cal('{ c.fallo = { herramienta: "delete_event", code: "upstream_error" }; return 0; }')
    errores_antes = len(nav.errores_js)
    await nav.evaluar(f'marcarPasoConAviso("{pasos7["Falla al borrar"]}")')
    await cerrar_con_x()
    tras_fallo = [await aviso(), suyo7 in (await cal('c.ids(c.PANEL)') or []), await cal('c.borrados().length')]
    await limpiar_llamadas()
    await cal('{ c.quitarAntesDeBorrar = true; return 0; }')
    resultado = await evaluar_o_nada(nav, f'store.update("pasos", "{pasos7["Ya borrado en el otro"]}", {{ hecho: true, fechaHecho: obtenerHoy() }}).then(() => borrarPasoDelCalendario("{pasos7["Ya borrado en el otro"]}"))') or {}
    comprobar('Borrar evento (M-08): si Google falla, no sale ningún aviso, no hay error de JavaScript y el evento sigue para la sincronización',
              tras_fallo[0] is None and tras_fallo[1] is True and tras_fallo[2] >= 1 and len(nav.errores_js) == errores_antes
              and not (await nav.evaluar('leerAjustes()') or {}).get('calendarioPanelOcupadoHasta'), str(tras_fallo))
    comprobar('Borrar evento (M-08): si otro dispositivo ya lo borró (not_found), cuenta como hecho y sin error',
              resultado.get('ok') is True and resultado.get('borrados') == 1, str(resultado))

    comprobar('Borrar evento (M-08): ninguna escritura fuera de «Panel de tareas» y sin errores de JavaScript',
              await cal('c.violaciones') == [] and not nav.errores_js, str(nav.errores_js[:3]))
    await nav.evaluar('fuentes.poner(fuentesManuales); delete window.__calBorrar; 0')
    for pid in (pid1, pid3, pid4, pid6, pid7):
        await nav.evaluar(f'cambiarEstadoProyecto("{pid}", "terminado")')


# Mide la casilla «Con fecha» y el campo de fecha de un formulario: el alto de la casilla y la separación que se ve,
# desde el texto «Con fecha» hasta la etiqueta de la fecha
JS_MEDIR_CON_FECHA = r'''(formulario => {
  if (!formulario) return null;
  const casilla = formulario.querySelector('input[name=conFecha]')?.closest('label');
  const campo = formulario.querySelector('[data-campo-fecha]');
  if (!casilla || !campo || campo.hidden) return null;
  const c = casilla.getBoundingClientRect(), t = casilla.querySelector('span').getBoundingClientRect();
  const f = campo.querySelector('label').getBoundingClientRect();
  return { altoCasilla: Math.round(c.height), separacion: Math.round(f.top - t.bottom) };
})'''


async def probar_editar_paso_con_fecha(nav):
    """Arreglo del 13 nov: al editar un paso, la casilla «Con fecha» va pegada a «Fecha del paso», como en «Nuevo paso»
    (antes medía 220 px de alto por la regla de la fila del paso). En 1280 y en 390 px. La casilla de la fila sigue
    igual (flex 1 1 220px, a lo ancho junto a los botones)."""
    hoy = await nav.evaluar('obtenerHoy()')
    proyecto = await crear_proyecto_de_prueba(nav, 'Editar con fecha', hoy, [('Paso con fecha para editar', False, hoy)])
    paso = (await nav.evaluar(js_pasos(proyecto)))[0]['id']
    medir = lambda selector: evaluar_o_nada(nav, f'({JS_MEDIR_CON_FECHA})(document.querySelector({json.dumps(selector)}))')
    medidas = {}
    for ancho in ('1280', '390'):
        if ancho == '390':
            await nav.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
        await nav.evaluar(f'location.hash = "#proyectos/{proyecto}"')
        await nav.esperar(700)
        fila = await nav.evaluar(f'(c => c ? getComputedStyle(c.closest("label")).flex : null)(document.querySelector(\'[data-paso-marcar="{paso}"]\'))')
        await pulsar_si_existe(nav, f'[data-accion="editar-paso"][data-paso="{paso}"]', 700)
        editar = await medir('[data-formulario="editar-paso"]')
        await pulsar_si_existe(nav, '[data-accion="cancelar-editar-paso"]', 500)
        await nav.evaluar('(f => { const c = f?.elements.conFecha; if (c && !c.checked) c.click(); })(document.querySelector("#form-nuevo-paso")); 0')
        await nav.esperar(300)
        nuevo = await medir('#form-nuevo-paso')
        await nav.evaluar('(f => { const c = f?.elements.conFecha; if (c && c.checked) c.click(); })(document.querySelector("#form-nuevo-paso")); 0')
        medidas[ancho] = {'editar': editar, 'nuevo': nuevo, 'fila': fila}
        if ancho == '390':
            await nav.enviar('Emulation.clearDeviceMetricsOverride')
            await nav.esperar(300)
    for ancho, m in medidas.items():
        editar, nuevo = m['editar'] or {}, m['nuevo'] or {}
        comprobar(f'Editar paso ({ancho} px): del texto «Con fecha» a «Fecha del paso» hay la misma separación que en «Nuevo paso» '
                  '(como mucho 40 px) y la casilla mide como mucho 60 px',
                  nuevo.get('separacion') is not None and editar.get('separacion') == nuevo.get('separacion') and editar.get('separacion') <= 40
                  and 0 < editar.get('altoCasilla', 0) <= 60, json.dumps(m, ensure_ascii=False))
    comprobar('Editar paso: la casilla de la fila del paso sigue igual (flex 1 1 220px)',
              all(m['fila'] == '1 1 220px' for m in medidas.values()), str([m['fila'] for m in medidas.values()]))
    comprobar('Editar paso: sin errores de JavaScript', not nav.errores_js, str(nav.errores_js[:3]))
    await nav.evaluar(f'cambiarEstadoProyecto("{proyecto}", "terminado")')


# ---------------------------------------------------------------------------
# Etapa 7d: subpestañas de Proyectos
# ---------------------------------------------------------------------------

CLAVE_SUBPESTANA_PROYECTOS = 'panel-dispositivo:subpestana:proyectos'
# Un selector por bloque, por subpestaña: sirve para ver que están en la suya y no en la otra
BLOQUES_POR_SUBPESTANA_PROYECTOS = {
    'tablero': ['.tablero', '[aria-labelledby=columna-en-curso]'],
    'seguimiento': ['#titulo-metas', '#titulo-pasos-semana', '#titulo-revision'],
}


async def probar_subpestanas_proyectos(nav):
    """Etapa 7d: Proyectos se reparte en Tablero y Seguimiento; cada bloque está solo en la suya, #proyectos abre la
    recordada (o Tablero), la vista de un proyecto no lleva barra, el aviso de inactividad sale en las dos y los accesos
    que cruzan de una a otra (Nuevo proyecto, Empezar la revisión) llegan con el foco en su sitio."""
    abierta = lambda: nav.evaluar('document.querySelector("#contenido [role=tab][aria-selected=true]")?.dataset.subpestana')
    await nav.evaluar(f'localStorage.removeItem("{CLAVE_SUBPESTANA_PROYECTOS}"); location.hash = "#proyectos"; 0')
    await nav.esperar(700)
    titulos = await nav.evaluar('[...document.querySelectorAll("#contenido [role=tab][data-subpestana]")].map(b => [b.dataset.subpestana, b.firstChild.textContent.trim()])')
    comprobar('Proyectos: dos subpestañas, Tablero y Seguimiento', titulos == [['tablero', 'Tablero'], ['seguimiento', 'Seguimiento']], str(titulos))
    comprobar('Proyectos: #proyectos, sin nada recordado, abre «Tablero»', await abierta() == 'tablero')

    # Cada subpestaña tiene sus bloques y ninguno de la otra; el aviso de inactividad (Rutas, del ejemplo) sale en las dos
    for nombre, propios in BLOQUES_POR_SUBPESTANA_PROYECTOS.items():
        await abrir_subpestana_proyectos(nav, nombre)
        ajenos = [bloque for otra, bloques in BLOQUES_POR_SUBPESTANA_PROYECTOS.items() if otra != nombre for bloque in bloques]
        presentes = await nav.evaluar(f'{json.dumps(propios)}.every(b => !!document.querySelector("#panel-subpestana " + b))')
        intrusos = await nav.evaluar(f'{json.dumps(ajenos)}.filter(b => !!document.querySelector(b))')
        comprobar(f'Proyectos › {nombre}: sus bloques están y los de la otra subpestaña no', presentes and intrusos == [], str(intrusos))
        comprobar(f'Proyectos › {nombre}: el aviso de inactividad sale arriba',
                  await nav.evaluar('document.querySelector("#panel-subpestana > .aviso")?.getAttribute("aria-label")?.startsWith("Aviso de inactividad")') is True)

    # #proyectos abre la recordada
    await nav.evaluar('location.hash = "#hoy"; 0')
    await nav.esperar(400)
    await nav.evaluar('location.hash = "#proyectos"; 0')
    await nav.esperar(600)
    comprobar('Proyectos: #proyectos abre la subpestaña recordada', await abierta() == 'seguimiento'
              and await nav.evaluar(f'localStorage.getItem("{CLAVE_SUBPESTANA_PROYECTOS}")') == 'seguimiento')

    # La vista de un proyecto no lleva barra de subpestañas y no cambia lo recordado
    await nav.evaluar('location.hash = "#proyectos/revista"; 0')
    await nav.esperar(600)
    comprobar('Proyectos: #proyectos/<id> muestra el proyecto, sin barra de subpestañas',
              await nav.texto('h1') == 'Revista literaria' and not await nav.evaluar('!!document.querySelector("#contenido [role=tablist]")')
              and await nav.evaluar(f'localStorage.getItem("{CLAVE_SUBPESTANA_PROYECTOS}")') == 'seguimiento')

    # «Nuevo proyecto» desde Seguimiento: abre Tablero con el formulario y el foco en el nombre; Cancelar lo cierra
    await abrir_subpestana_proyectos(nav, 'seguimiento')
    await nav.pulsar('[data-accion="nuevo-proyecto"]', 700)
    comprobar('«Nuevo proyecto» desde Seguimiento: abre Tablero con el formulario y el foco en el nombre',
              await abierta() == 'tablero' and await nav.evaluar('!!document.querySelector("#panel-subpestana #form-nuevo-proyecto")')
              and await nav.evaluar('document.activeElement.id') == 'proyecto-nombre')
    await nav.evaluar('(c => { c.value = "Borrador sin crear"; c.dispatchEvent(new Event("input", { bubbles: true })); })(document.querySelector("#proyecto-nombre"))')
    await nav.pulsar('[data-accion="cancelar-nuevo-proyecto"]', 500)
    comprobar('Cancelar «Nuevo proyecto»: cierra el formulario y devuelve el foco al botón',
              not await nav.evaluar('!!document.querySelector("#form-nuevo-proyecto")') and await nav.evaluar('document.activeElement.dataset.accion') == 'nuevo-proyecto')

    # «Empezar la revisión» desde Hoy (domingo simulado): llega a Seguimiento con el foco en el borrador
    domingo = await nav.evaluar('calcularSemana(obtenerHoy())[6]')
    await nav.evaluar(f'simularHoy("{domingo}"); location.hash = "#hoy"; 0')
    await nav.esperar(700)
    await abrir_subpestana_proyectos(nav, 'tablero')
    await nav.evaluar('location.hash = "#hoy"; 0')
    await nav.esperar(700)
    await nav.pulsar('[data-accion="empezar-revision"]', 900)
    comprobar('«Empezar la revisión» desde Hoy: abre Seguimiento con el foco en el borrador',
              await abierta() == 'seguimiento' and await nav.evaluar('document.activeElement.id') == 'revision-avanzado')
    await nav.evaluar('simularHoy(null); 0')


async def probar_avisos_de_subpestanas_proyectos(nav):
    """Contador de Proyectos › Tablero: los proyectos En curso parados (14 días o más); Seguimiento no tiene contador."""
    hoy = '2026-11-04'
    proyectos = [{'id': 'a', 'estado': 'en-curso', 'ultimaActividad': '2026-10-01'}, {'id': 'b', 'estado': 'en-curso', 'ultimaActividad': hoy},
                 {'id': 'c', 'estado': 'en-pausa', 'ultimaActividad': '2026-10-01'}]
    cuentas = await nav.evaluar(f'contarAvisosDeSubpestanas("proyectos", {json.dumps({"proyectos": proyectos})}, "{hoy}")')
    comprobar('Avisos de Proyectos: Tablero = 1 parado; Seguimiento sin contador', cuentas == {'tablero': 1, 'seguimiento': 0}, str(cuentas))
