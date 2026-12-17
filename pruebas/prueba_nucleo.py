"""Pruebas del núcleo: navegación, tareas, cajón, Ajustes, copia de seguridad, calendario, cabecera y lo que
comparten todas las secciones (Etapa 7b). Se lanzan desde pruebas/prueba_navegador.py, en su orden."""
from ayudas import *  # comprobar, Navegador, constantes y ayudas comunes


TAREAS_EN_EJEMPLO = 24
PENDIENTES_EN_EJEMPLO = 20  # 18 tareas + 2 pasos de proyecto con fecha («Revisión y entrega» y «Revisar la versión móvil»)
PLATOS_EN_EJEMPLO = 21
DIAS_AVISO_COPIA = 7
TAMANOS_PRUEBA_MOVIL = [85, 100, 115, 130, 150]  # Tamaños del texto que se prueban a 390 px
ESPERA_MAXIMA_DESCARGA_S = 10
ALTO_PANTALLA_ENORME = 6000  # Para que todo el cajón quepa sin desplazar


async def esperar_fichero(ruta):
    """Espera a que el navegador termine de descargar un fichero (devuelve True si llega a tiempo)."""
    limite = time.time() + ESPERA_MAXIMA_DESCARGA_S
    while time.time() < limite:
        if os.path.exists(ruta):
            return True
        await asyncio.sleep(0.2)
    return False


# ---------------------------------------------------------------------------
# Etapa 1: esqueleto, datos y copia de seguridad
# ---------------------------------------------------------------------------

async def probar_arranque_y_ejemplo(nav, carpeta):
    await nav.evaluar('localStorage.clear(); location.hash = "#hoy"; location.reload()')
    await nav.esperar(1500)
    titulo = await nav.texto('h1')
    comprobar('Hoy muestra la fecha de hoy', titulo == await nav.evaluar('formatearFechaLarga(obtenerHoy())'), titulo)
    comprobar('Pestaña Hoy marcada', await nav.evaluar('document.querySelector("[aria-current=page]").dataset.pagina') == 'hoy')
    comprobar('Cajón abierto en Hoy', await nav.evaluar('!document.querySelector("#cajon").hidden'))
    comprobar('Estado vacío con «Cargar ejemplo»', await nav.evaluar('!!document.querySelector("main [data-accion=cargar-ejemplo]")'))
    comprobar('Aviso de copia (nunca)', await nav.evaluar('!!document.querySelector(".aviso-copia")'))

    await nav.evaluar('location.hash = "#hoy/semana"; 0')   # Los hábitos viven en la subpestaña «Semana»
    await nav.esperar(500)
    comprobar('Sin datos: salen los 2 hábitos decididos sin guardarlos', await nav.evaluar('document.querySelectorAll(".habito").length') == 2 and await nav.evaluar('store.list("habitos").then(l => l.length)') == 0)
    # Con fetch bloqueado (como al abrir por file://) el ejemplo debe cargarse igual, sin diálogo de «Elegir fichero»
    await nav.evaluar('window.fetch = () => Promise.reject(new Error("bloqueado")); 0')
    await nav.pulsar('main [data-accion=cargar-ejemplo]', 1200)
    comprobar('Ejemplo cargado sin fetch ni diálogo', not await nav.evaluar('document.querySelector("#dialogo").open'))
    comprobar('Ejemplo cargado', await nav.contar_tareas() == TAREAS_EN_EJEMPLO)
    comprobar('Al cargar el ejemplo los hábitos no se duplican', await nav.evaluar('document.querySelectorAll(".habito").length') == 2 and await nav.evaluar('store.list("habitos").then(l => listarHabitos(l).length)') == 2)
    fecha_areas = await nav.evaluar('store.get("tasks","t01").then(t => t.fecha)')
    comprobar('Fechas del ejemplo desplazadas', fecha_areas == await nav.evaluar('sumarDias(obtenerHoy(), -2)'), fecha_areas)
    mes = await nav.evaluar('store.get("ingresos","i1").then(i => i.mes)')
    comprobar('Meses del ejemplo desplazados', mes == await nav.evaluar('obtenerHoy().slice(0, 7)'), mes)
    comprobar('Contador de pendientes', await nav.texto('#abrir-hoja .contador') == str(PENDIENTES_EN_EJEMPLO))

    await nav.evaluar('location.hash = "#hoy/ahora"; location.reload()')   # Semana cierra el cajón: se recarga en Ahora
    await nav.esperar(1200)
    comprobar('Los datos siguen tras recargar', not await nav.evaluar('!!document.querySelector("main [data-accion=cargar-ejemplo]")'))
    await nav.captura(os.path.join(carpeta, 'hoy-escritorio.png'))
    comprobar('Cajón sigue abierto tras redimensionar', await nav.evaluar('!document.querySelector("#cajon").hidden'))
    comprobar('Botón de copia en naranja sin copia', await nav.evaluar('document.querySelector("#menu-copia summary").classList.contains("necesita-copia")'))


async def probar_navegacion(nav):
    for pagina in ['estudios', 'proyectos', 'hogar']:
        await nav.evaluar(f'location.hash = "#{pagina}"')
        await nav.esperar(400)
        correcto = (await nav.evaluar('document.querySelector("[aria-current=page]").dataset.pagina') == pagina
                    and await nav.evaluar('document.querySelector("#cajon").hidden')
                    and await nav.evaluar('!document.querySelector("#pestana-cajon").hidden'))
        comprobar(f'Ruta #{pagina} con el cajón cerrado', correcto)
    await nav.evaluar('location.hash = "#proyectos/revista"')
    await nav.esperar(400)
    comprobar('Ruta #proyectos/revista', await nav.texto('h1') == 'Revista literaria')
    await nav.pulsar('#pestana-cajon', 200)
    comprobar('La pestaña abre el cajón y lleva el foco', await nav.evaluar('!document.querySelector("#cajon").hidden && document.activeElement.id') == 'cajon-titulo')
    await nav.pulsar('#cerrar-cajon', 200)
    comprobar('Cerrar el cajón devuelve el foco', await nav.evaluar('document.activeElement.id') == 'pestana-cajon')


async def probar_copia_de_seguridad(nav, descargas):
    hoy = await nav.evaluar('obtenerHoy()')
    await nav.evaluar('exportarCopia()')
    await esperar_fichero(os.path.join(descargas, f'panel-copia-{hoy}.json'))
    ficheros = os.listdir(descargas)
    # M-05: el resumen va dentro del .json; ya no se descarga un .md aparte
    comprobar('Descarga el .json con fecha', f'panel-copia-{hoy}.json' in ficheros, str(ficheros))
    comprobar('Última copia: hoy', await nav.texto('#texto-copia') == 'Última copia: hoy')
    with open(os.path.join(descargas, f'panel-copia-{hoy}.json'), encoding='utf-8') as fichero:
        copia = json.load(fichero)
    comprobar('La copia lleva la versión actual del formato', copia['version'] == await nav.evaluar('VERSION_COPIA'))
    comprobar('La copia contiene todo', len(copia['colecciones']['tasks']) == TAREAS_EN_EJEMPLO and len(copia['colecciones']['platos']) == PLATOS_EN_EJEMPLO)

    # Cargar ejemplo con datos: ofrece copia; cancelar no cambia nada
    await nav.evaluar('cargarEjemplo(); 0')
    await nav.esperar(300)
    comprobar('Con datos, «Cargar ejemplo» ofrece 3 opciones', await nav.evaluar('document.querySelector("#dialogo").open && document.querySelectorAll("#dialogo-botones button").length') == 3)
    await nav.evaluar('document.querySelector("#dialogo").close()')
    await nav.esperar(300)
    comprobar('Cancelar no cambia nada', await nav.contar_tareas() == TAREAS_EN_EJEMPLO)
    for nombre in os.listdir(descargas):
        os.remove(os.path.join(descargas, nombre))
    await nav.evaluar('cargarEjemplo(); 0')
    await nav.esperar(300)
    await nav.pulsar_opcion_dialogo(1, 1500)
    descargada = await esperar_fichero(os.path.join(descargas, f'panel-copia-{hoy}.json'))
    comprobar('«Descargar copia y seguir» descarga y carga', descargada and await nav.contar_tareas() == TAREAS_EN_EJEMPLO)

    # Una copia real no puede entrar por «Cargar ejemplo» (sus fechas se moverían)
    await nav.evaluar('const leerOriginal = leerFicheroEjemplo; leerFicheroEjemplo = async () => (' + json.dumps(copia) + '); 0')
    await nav.evaluar('cargarEjemplo(); 0')
    await nav.esperar(300)
    await nav.pulsar_opcion_dialogo(0, 500)
    comprobar('Copia real rechazada en «Cargar ejemplo»', 'no es el de ejemplo' in await nav.texto('#notificacion'))
    await nav.evaluar('leerFicheroEjemplo = leerOriginal; 0')

    await nav.pulsar('#menu-copia summary', 100)
    await nav.pulsar('[data-accion=borrar]', 200)
    comprobar('Borrar ofrece descargar copia', await nav.texto('#dialogo-botones [data-indice="1"]') == 'Descargar copia y seguir')
    await nav.pulsar_opcion_dialogo(0)
    comprobar('Datos borrados', not await nav.evaluar('hayDatosGuardados()'))

    await nav.evaluar('pedirFicheroJSON = async () => (' + json.dumps(copia) + ')')
    await nav.evaluar('importarCopia()')
    await nav.esperar(1000)
    fecha_original = next(t['fecha'] for t in copia['colecciones']['tasks'] if t['id'] == 't01')
    comprobar('Copia restaurada sin mover fechas', await nav.contar_tareas() == TAREAS_EN_EJEMPLO and await nav.evaluar('store.get("tasks","t01").then(t => t.fecha)') == fecha_original)
    await nav.evaluar('pedirFicheroJSON = async () => ({ app: "otra" })')
    await nav.evaluar('importarCopia()')
    await nav.esperar(200)
    comprobar('Rechaza un fichero que no es copia', 'no es una copia' in await nav.texto('#notificacion'))

    # «A partir de» N días (DECISIONES.md · Ajustes: paso 5d)
    await nav.evaluar(f'guardarAjuste({{ ultimaCopia: sumarDias(obtenerHoy(), -{DIAS_AVISO_COPIA}) }})')
    await nav.esperar(400)
    comprobar(f'Aviso a partir de los {DIAS_AVISO_COPIA} días', await nav.evaluar('!!document.querySelector(".aviso-copia")') and await nav.texto('#texto-copia') == f'Última copia: hace {DIAS_AVISO_COPIA} días')
    await nav.evaluar(f'guardarAjuste({{ ultimaCopia: sumarDias(obtenerHoy(), -{DIAS_AVISO_COPIA - 1}) }})')
    await nav.esperar(400)
    comprobar(f'Sin aviso a los {DIAS_AVISO_COPIA - 1} días', await nav.evaluar('!document.querySelector(".aviso-copia")'))

    await nav.pulsar('#boton-sincronizar')
    comprobar('«Sincronizar» avisa de que no hay conector', 'Sin conector' in await nav.texto('#notificacion'))


PATRON_ETAPA_YA_HECHA = re.compile(r'(llega|llegará|se construye)[^.]{0,40}en la Etapa [1-6]\b|Sin conector todavía|\(Etapa [1-6]\)', re.IGNORECASE)


async def probar_textos_de_etapas(nav):
    """K: ninguna página promete para «la Etapa N» algo de una etapa ya hecha (1 a 6). La Etapa 10 (GitHub) sí puede salir."""
    hash_antes = await nav.evaluar('location.hash')
    encontrados = {}
    for pagina in ('hoy', 'estudios', 'proyectos', 'hogar', 'ajustes', 'ajustes/fuentes'):
        await nav.evaluar(f'location.hash = "#{pagina}"; 0')
        await nav.esperar(600)
        texto = await nav.evaluar('document.querySelector("#contenido").innerText')
        motivos = await nav.evaluar('fuentes.estado().then(e => Object.values(e).map(f => f && f.motivo || "").join(" | "))')
        hallados = [m.group(0) for m in PATRON_ETAPA_YA_HECHA.finditer(f'{texto} {motivos}')]
        if hallados:
            encontrados[pagina] = hallados
    await nav.evaluar(f'location.hash = {json.dumps(hash_antes or "#hoy")}; 0')
    await nav.esperar(400)
    comprobar('Textos (K): ninguna página dice que algo «llega en la Etapa 1–6» (ya hechas) ni «Sin conector todavía»', not encontrados, str(encontrados))
    # «Llega en la Etapa 10» (GitHub) se acepta: el patrón no lo confunde con «Etapa 1». Se mira también en la vista de un proyecto.
    await nav.evaluar('location.hash = "#proyectos/revista"; 0')
    await nav.esperar(500)
    texto_proyecto = await nav.evaluar('document.querySelector("#contenido").innerText')
    await nav.evaluar(f'location.hash = {json.dumps(hash_antes or "#hoy")}; 0')
    await nav.esperar(400)
    comprobar('Textos (K): la vista de un proyecto dice «Llega en la Etapa 10» y el patrón de etapas ya hechas lo acepta',
              'Llega en la Etapa 10' in texto_proyecto and 'Etapa 8' not in texto_proyecto
              and not PATRON_ETAPA_YA_HECHA.search('Llega en la Etapa 10'), ' '.join(texto_proyecto.split())[:300])


async def probar_registro_secciones(nav):
    """7b: el menú, las rutas y el título salen de registrarSeccion; una sección nueva («Ocio») aparece sin tocar las demás."""
    hash_antes = await nav.evaluar('location.hash')
    menu = await nav.evaluar('[...document.querySelectorAll(".menu-principal a")].map(a => `${a.dataset.pagina}:${a.textContent}`)')
    registradas = await evaluar_o_nada(nav, 'typeof seccionesEnOrden === "function" ? seccionesEnOrden().map(s => s.id) : null')
    comprobar('Secciones: el menú tiene Hoy, Estudios, Proyectos y Hogar, en el orden de su registro (registrarSeccion)',
              menu == ['hoy:Hoy', 'estudios:Estudios', 'proyectos:Proyectos', 'hogar:Hogar']
              and registradas == ['hoy', 'estudios', 'proyectos', 'hogar'], f'{menu} {registradas}')
    # Una sección inventada, registrada en caliente como lo haría su fichero
    registrada = await evaluar_o_nada(nav, '''(() => {
        if (typeof registrarSeccion !== "function") return false;
        registrarSeccion({ id: "ocio", titulo: "Ocio", orden: 5,
            vista: async () => ({ cabecera: "<h1>Ocio</h1>", cuerpo: '<section class="tarjeta"><p id="prueba-ocio">Libros y series</p></section>' }) });
        pintarMenuSecciones();
        return true;
    })()''')
    if registrada:
        await nav.evaluar('location.hash = "#ocio"; 0')
        await nav.esperar(600)
    ocio = await nav.evaluar('({ menu: [...document.querySelectorAll(".menu-principal a")].map(a => a.dataset.pagina), '
                             'actual: document.querySelector(".menu-principal [aria-current=page]")?.dataset.pagina, '
                             'titulo: document.title, texto: document.querySelector("#prueba-ocio")?.textContent, hash: location.hash })')
    comprobar('Secciones: una sección nueva («Ocio», orden 5) sale la última en el menú, con su ruta #ocio, su vista y su título',
              registrada and ocio['menu'] == ['hoy', 'estudios', 'proyectos', 'hogar', 'ocio'] and ocio['actual'] == 'ocio'
              and ocio['titulo'] == 'Ocio · Mi panel' and ocio['texto'] == 'Libros y series' and ocio['hash'] == '#ocio', str(ocio))
    # Se deja todo como estaba
    if registrada:
        await nav.evaluar('delete SECCIONES.ocio; delete PAGINAS.ocio; delete VISTAS.ocio; pintarMenuSecciones(); 0')
    await nav.evaluar(f'location.hash = {json.dumps(hash_antes or "#hoy")}; 0')
    await nav.esperar(500)


async def probar_contrato_secciones(nav):
    """7b: lo que una sección da a Hoy (resumen, preparar antes de pintar) y sus enganches (alQuitarTarea) llegan por
    el registro, en el orden del menú. Se prueba con una sección inventada («Ocio») que se quita al final."""
    hash_antes = await nav.evaluar('location.hash')
    registrada = await evaluar_o_nada(nav, '''(() => {
        if (typeof registrarSeccion !== "function") return false;
        window.__ocio = { preparada: 0, quitadas: [] };
        registrarSeccion({ id: "ocio", titulo: "Ocio", orden: 5,
            vista: async () => ({ cabecera: "<h1>Ocio</h1>", cuerpo: "" }),
            paraHoy: {
                resumen: () => '<section class="tarjeta" id="resumen-ocio"><h2>Ocio</h2></section>',
                prepararAntesDePintar: async () => { window.__ocio.preparada++; return false; }
            },
            enganches: { alQuitarTarea: (tareaId) => window.__ocio.quitadas.push(tareaId) } });
        return true;
    })()''')
    await nav.evaluar('location.hash = "#hoy/semana"; 0')
    await nav.esperar(300)
    await nav.evaluar('programarRepintado(); 0')
    await nav.esperar(700)
    hoy = await nav.evaluar('''(() => {
        const ocio = document.querySelector("#resumen-ocio");
        const hermanos = ocio ? [...ocio.parentElement.children] : [];
        return { hay: !!ocio, ultimo: hermanos.at(-1) === ocio, cuantos: hermanos.length, preparada: window.__ocio?.preparada || 0 };
    })()''')
    comprobar('Contrato: el resumen de una sección nueva sale en Hoy, el último de «Resúmenes» (orden del menú), y se le deja '
              'preparar sus datos antes de pintar', hoy['hay'] and hoy['ultimo'] and hoy['cuantos'] == 7 and hoy['preparada'] >= 1, str(hoy))
    await evaluar_o_nada(nav, 'cerrarEdicionDe("tarea-de-prueba-ocio")')
    quitadas = await nav.evaluar('window.__ocio?.quitadas || []')
    hogar = await evaluar_o_nada(nav, '''(s => !!s && typeof s.paraHoy?.resumen === "function"
        && typeof s.paraHoy?.prepararAntesDePintar === "function" && typeof s.enganches?.alQuitarTarea === "function")
        (typeof SECCIONES === "object" ? SECCIONES.hogar : null)''')
    comprobar('Contrato: al quitar una tarea se avisa a cada sección (alQuitarTarea); Hogar da su resumen, sus fijos del mes y '
              'su enganche por el registro', quitadas == ['tarea-de-prueba-ocio'] and hogar, f'{quitadas} {hogar}')
    if registrada:
        await nav.evaluar('delete SECCIONES.ocio; delete PAGINAS.ocio; delete VISTAS.ocio; delete window.__ocio; 0')
    await nav.evaluar(f'location.hash = {json.dumps(hash_antes or "#hoy")}; 0')
    await nav.evaluar('programarRepintado(); 0')
    await nav.esperar(500)


def probar_secciones_separadas():
    """7b: las secciones ya separadas viven en src/secciones/<sección>/ y no tienen cruces (ni usan otra sección ni
    el núcleo o otra sección las usa a ellas)."""
    construir = cargar_construir()
    if not hasattr(construir, 'buscar_cruces'):
        comprobar(f'Secciones separadas ({", ".join(SECCIONES_SEPARADAS)}): en su carpeta y sin cruces', False, 'no existe buscar_cruces')
        return
    ficheros = construir.leer_ficheros_javascript()
    cruces, _ = construir.buscar_cruces(ficheros)
    problemas = []
    for seccion in SECCIONES_SEPARADAS:
        en_carpeta = [ruta for ruta in ficheros if ruta.startswith(f'secciones/{seccion}/js/')]
        fuera = [ruta for ruta in ficheros if construir.seccion_de(ruta) == seccion and ruta not in en_carpeta]
        con_cruce = [f'{ruta} → {nombre}' for ruta, desde, nombre, _, hacia in cruces if seccion in (desde, hacia)]
        if not en_carpeta or fuera or con_cruce:
            problemas.append(f'{seccion}: {len(en_carpeta)} en su carpeta, fuera {fuera}, cruces {con_cruce}')
    comprobar(f'Secciones separadas ({", ".join(SECCIONES_SEPARADAS)}): en su carpeta y sin cruces', not problemas, str(problemas))


async def probar_contrato_elementos(nav):
    """7b: lo que una sección da con fecha (paraHoy.elementosConFecha, con su casilla y su chip), al calendario
    (calendario.eventos) y al borrar una tarea (limpiarAlBorrarTarea) llega por el registro. Con una sección inventada."""
    hash_antes = await nav.evaluar('location.hash')
    registrada = await evaluar_o_nada(nav, '''(() => {
        if (typeof registrarSeccion !== "function") return false;
        window.__ocio = { colecciones: [], limpiadas: [] };
        const pelicula = { id: "ocio:peli", titulo: "Ver una película de prueba", fecha: obtenerHoy(), hecha: false, categoria: "hogar",
            casilla: { atributo: "data-ocio-id", valor: "peli" }, etiqueta: "Ocio · Cine" };
        registrarSeccion({ id: "ocio", titulo: "Ocio", orden: 5, vista: async () => ({ cabecera: "<h1>Ocio</h1>", cuerpo: "" }),
            paraHoy: { colecciones: ["ocio-prueba"], elementosConFecha: (datos) => { window.__ocio.colecciones.push(Array.isArray(datos["ocio-prueba"])); return [pelicula]; } },
            calendario: { colecciones: ["ocio-prueba"], eventos: (datos, hoy) => [{ clave: "ocio:peli", descripcion: "", titulo: "Película", fecha: hoy }] },
            enganches: { limpiarAlBorrarTarea: async (tareaId, cambiar) => { window.__ocio.limpiadas.push([tareaId, typeof cambiar]); } } });
        return true;
    })()''')
    await nav.evaluar('location.hash = "#estudios"; 0')
    await nav.esperar(300)
    await nav.evaluar('programarRepintado(); 0')
    await nav.esperar(800)
    cajon = await nav.evaluar('''(() => {
        const casilla = document.querySelector('#cajon input[data-ocio-id="peli"]');
        const fila = casilla?.closest(".fila-tarea");
        return { casilla: !!casilla, chip: fila?.querySelector(".chip")?.textContent, botones: fila ? fila.querySelectorAll("button").length : -1,
                 enLista: window.__ocio ? undefined : null };
    })()''')
    elementos = await nav.evaluar('leerTareasYPasos().then(l => l.some(e => e.id === "ocio:peli"))')
    comprobar('Contrato: un elemento con fecha de una sección sale con las tareas (cajón, contador, foco), con su casilla y su chip '
              'y sin «Borrar»', elementos and cajon['casilla'] and cajon['chip'] == 'Ocio · Cine' and cajon['botones'] == 0
              and (await nav.evaluar('window.__ocio?.colecciones.every(Boolean) && window.__ocio.colecciones.length > 0')) is True,
              f'{elementos} {cajon}')
    calendario = await evaluar_o_nada(nav, '''leerDatosParaElCalendario().then(({ datos }) => ({
        leida: Array.isArray(datos["ocio-prueba"]),
        claves: eventosDeseadosDelCalendario(datos, obtenerHoy()).map(e => e.clave) }))''') or {}
    claves = calendario.get('claves', [])
    comprobar('Contrato: los eventos de calendario de una sección van detrás de los de las tareas y de los pasos (orden del menú), '
              'con su colección leída', calendario.get('leida') and claves[-1:] == ['ocio:peli']
              and any(c.startswith('paso:') for c in claves) and any(c.startswith('tarea:') for c in claves), str(calendario)[:300])
    await nav.evaluar('store.set("tasks", "tarea-prueba-ocio", { id: "tarea-prueba-ocio", titulo: "Tarea de prueba", categoria: "hogar", hecha: false })')
    borrada = await evaluar_o_nada(nav, 'borrarTareaPropia("tarea-prueba-ocio").then(r => !!r)')
    limpiadas = await nav.evaluar('window.__ocio?.limpiadas || []')
    comprobar('Contrato: al borrar una tarea tuya, cada sección limpia lo suyo con «cambiar» (para «Deshacer»)',
              borrada and limpiadas == [['tarea-prueba-ocio', 'function']], f'{borrada} {limpiadas}')
    await nav.evaluar('store.remove("tasks", "tarea-prueba-ocio")')
    if registrada:
        await nav.evaluar('delete SECCIONES.ocio; delete PAGINAS.ocio; delete VISTAS.ocio; delete window.__ocio; 0')
    await nav.evaluar(f'location.hash = {json.dumps(hash_antes or "#hoy")}; 0')
    await nav.evaluar('programarRepintado(); 0')
    await nav.esperar(500)


async def probar_contrato_enganches(nav):
    """7b: los enganches que estrenó Estudios (prepararDatos, ocultarTarea, sincronizar, alRestaurarAjustes), sus
    bloques de Ajustes, la conversión de copias antiguas y el título y los campos de sus eventos de calendario llegan
    por el registro. Con una sección inventada («Ocio») que se quita al final."""
    hash_antes = await nav.evaluar('location.hash')
    registrada = await evaluar_o_nada(nav, '''(() => {
        if (typeof registrarSeccion !== "function") return false;
        window.__ocio = { sincronizada: 0, restaurada: 0 };
        const oculta = (tarea) => String(tarea.titulo).startsWith("OCULTA-OCIO");
        registrarSeccion({ id: "ocio", titulo: "Ocio", orden: 5, vista: async () => ({ cabecera: "<h1>Ocio</h1>", cuerpo: "" }),
            ajustes: { bloques: { hogar: () => '<section class="tarjeta" id="bloque-ocio"><h2>Ocio</h2></section>' },
                       enFuentes: () => '<p id="en-fuentes-ocio">Ocio en Fuentes</p>' },
            copia: { convertirDesdeVersion: (colecciones, version) => ({ ...colecciones, ocioVersion: version,
                                                                         ocioPasos: [...(colecciones.ocioPasos || []), version] }) },
            calendario: { tituloDeTarea: (tarea) => (tarea.id === "tarea-cal-ocio" ? "Ocio: " + tarea.titulo : null),
                          extrasDeTareas: () => new Map([["tarea-cal-ocio", { deOcio: true }]]) },
            enganches: {
                prepararDatos: (datos) => ({ ...datos, tasks: datos.tasks.filter((tarea) => !oculta(tarea)), ocioPreparado: true }),
                ocultarTarea: oculta,
                sincronizar: async () => { window.__ocio.sincronizada++; },
                alRestaurarAjustes: () => { window.__ocio.restaurada++; } } });
        return true;
    })()''')
    await nav.evaluar('store.set("tasks", "tarea-oculta-ocio", { id: "tarea-oculta-ocio", titulo: "OCULTA-OCIO prueba", categoria: "hogar", '
                      'fecha: obtenerHoy(), hecha: false })')
    datos = await evaluar_o_nada(nav, '''Promise.all([leerDatosParaPintar(), leerTareasYPasos()]).then(([datos, elementos]) => ({
        preparado: datos.ocioPreparado === true, enPintar: datos.tasks.some((t) => t.id === "tarea-oculta-ocio"),
        enElementos: elementos.some((t) => t.id === "tarea-oculta-ocio") }))''') or {}
    comprobar('Contrato: una sección prepara los datos que se pintan (prepararDatos) y aparta tareas de las listas, el cajón y '
              'el contador (ocultarTarea)', datos.get('preparado') and datos.get('enPintar') is False and datos.get('enElementos') is False,
              str(datos))
    await nav.evaluar('store.remove("tasks", "tarea-oculta-ocio")')
    await nav.evaluar('location.hash = "#ajustes/hogar"; 0')
    await nav.esperar(700)
    bloque = await nav.evaluar('!!document.querySelector("#contenido #bloque-ocio")')
    await nav.evaluar('location.hash = "#ajustes/fuentes"; 0')
    await nav.esperar(700)
    en_fuentes = await nav.evaluar('!!document.querySelector("#form-enlaces #en-fuentes-ocio")')
    practicas = await nav.evaluar('!!document.querySelector("#form-enlaces #estado-practicas-ajustes")')
    await evaluar_o_nada(nav, 'avisarSeccionesAlRestaurarAjustes()')
    restaurada = await nav.evaluar('window.__ocio?.restaurada || 0')
    comprobar('Contrato: una sección añade bloques a un grupo de Ajustes y algo al formulario de Fuentes (junto al estado de '
              'las prácticas de Estudios), y se entera de «Restaurar todo»', bloque and en_fuentes and practicas and restaurada == 1,
              f'{bloque} {en_fuentes} {practicas} {restaurada}')
    convertidas = await evaluar_o_nada(nav, 'convertirColeccionesAVersionActual({ notas: [{ id: "n1", tareaId: "t", nota: 7.5 }] }, 2)') or {}
    comprobar('Contrato: al convertir una copia antigua, cada sección convierte lo suyo (Estudios: notas 7,5 → 75 décimas)',
              convertidas.get('ocioVersion') == 2 and convertidas.get('notas', [{}])[0].get('notaDecimas') == 75, str(convertidas))
    desde_1 = await evaluar_o_nada(nav, '''(() => {
        const convertidas = convertirColeccionesAVersionActual({ notas: [{ id: "n1", tareaId: "t", nota: 7.5 }],
            ingresos: [{ id: "i1", mes: "2026-10", concepto: "Viejo", importe: 12.34, cobrado: true }] }, 1);
        return { pasos: convertidas.ocioPasos, nota: convertidas.notas[0].notaDecimas,
                 ingreso: convertidas.ingresos[0].importeCentimos, deHogar: typeof SECCIONES.hogar?.copia?.convertirDesdeVersion };
    })()''') or {}
    comprobar('Contrato: una copia de la versión 1 se convierte paso a paso (cada sección recibe 1 y luego 2): Hogar pasa los '
              'importes a céntimos y Estudios las notas a décimas, cada una con su copia.convertirDesdeVersion',
              desde_1.get('pasos') == [1, 2] and desde_1.get('nota') == 75 and desde_1.get('ingreso') == 1234
              and desde_1.get('deHogar') == 'function', str(desde_1))
    evento = await evaluar_o_nada(nav, '''eventosDeseadosDelCalendario({ tasks: [{ id: "tarea-cal-ocio", titulo: "Película",
        fecha: obtenerHoy(), hecha: false }] }, obtenerHoy())[0]''') or {}
    comprobar('Contrato: una sección da el título y campos extra del evento de una tarea en el calendario «Panel de tareas»',
              evento.get('titulo') == 'Ocio: Película' and evento.get('deOcio') is True, str(evento))
    await nav.evaluar('document.querySelector("#boton-sincronizar").click(); 0')
    await nav.esperar(800)
    sincronizada = await nav.evaluar('window.__ocio?.sincronizada || 0')
    comprobar('Contrato: «Sincronizar ahora» de la cabecera llama a cada sección que sabe sincronizar', sincronizada == 1, str(sincronizada))
    if registrada:
        await nav.evaluar('delete SECCIONES.ocio; delete PAGINAS.ocio; delete VISTAS.ocio; delete window.__ocio; 0')
    await nav.evaluar('document.querySelector("#notificacion-cerrar")?.click(); 0')
    await nav.evaluar(f'location.hash = {json.dumps(hash_antes or "#hoy")}; 0')
    await nav.evaluar('claveFocoPendiente = null; programarRepintado(); 0')
    await nav.esperar(600)


async def probar_enlaces(nav):
    await nav.evaluar('location.hash = "#ajustes"')
    await nav.esperar(400)
    comprobar('Sin enlaces en el código', await nav.evaluar('document.querySelectorAll("#form-enlaces a.boton").length') == 0)
    await nav.evaluar('document.querySelector("#enlace-aula").value = "javascript:alert(1)"; document.querySelector("#form-enlaces").requestSubmit()')
    await nav.esperar(400)
    comprobar('Rechaza «javascript:»', await nav.evaluar('document.querySelector("#enlace-aula").getAttribute("aria-invalid")') == 'true')
    await nav.evaluar('document.querySelector("#enlace-aula").value = "https://ejemplo.org/aula"; document.querySelector("#form-enlaces").requestSubmit()')
    await nav.esperar(500)
    comprobar('Enlace guardado en ajustes y en la cabecera',
              await nav.evaluar('document.querySelector("#form-enlaces a.boton").href') == 'https://ejemplo.org/aula'
              and await nav.evaluar('store.get("ajustes","general").then(a => a.enlaces.aula)') == 'https://ejemplo.org/aula')
    # «Repositorio de prácticas» (revisión de la versión 14): se entiende solo, con su ayuda; en la cabecera, su nombre nuevo
    campo = await evaluar_o_nada(nav, '''(i => i ? { etiqueta: document.querySelector('label[for="enlace-repositorio"]')?.textContent.trim(),
        ayuda: (i.getAttribute("aria-describedby") || "").split(" ").map(id => document.getElementById(id)?.textContent.trim() || "").join(" | ") } : null)
        (document.querySelector("#enlace-repositorio"))''') or {}
    cabecera = await nav.evaluar('[...document.querySelectorAll("#form-enlaces .campo-con-boton a")].map(a => a.getAttribute("aria-label")).join(" | ")')
    comprobar('Ajustes: «Enlace a tus prácticas (opcional)» con su ayuda (acceso directo, el panel no lo lee, vacío = sin enlace); sin menú «Enlaces» en la barra',
              campo.get('etiqueta') == 'Enlace a tus prácticas (opcional)'
              and 'Solo es un acceso directo: el botón «Abrir» de Ajustes' in campo.get('ayuda', '') and 'El panel no lo lee.' in campo.get('ayuda', '')
              and 'Vacío = sin enlace.' in campo.get('ayuda', '') and not await nav.se_ve('#menu-enlaces')
              and 'Repositorio de prácticas' not in cabecera, f'{campo} {cabecera}')


# ---------------------------------------------------------------------------
# Etapa 2a: tareas
# ---------------------------------------------------------------------------

async def probar_reglas_de_fechas(nav):
    casos_fin_de_mes = [
        ('2027-01-31', 1, '2027-02-28'),   # febrero normal
        ('2028-01-31', 1, '2028-02-29'),   # febrero bisiesto
        ('2026-03-31', 1, '2026-04-30'),   # mes de 30 días
        ('2026-12-31', 2, '2027-02-28'),   # cruzando de año
        ('2026-11-15', 3, '2027-02-15'),   # día normal
    ]
    for desde, meses, esperado in casos_fin_de_mes:
        obtenido = await nav.evaluar(f'sumarMesesAFecha("{desde}", {meses})')
        comprobar(f'Fin de mes: {desde} + {meses} mes(es) = {esperado}', obtenido == esperado, obtenido)

    casos_repeticion = [
        ('2026-11-01', 3, 'dias', '2026-11-04'),
        ('2026-11-01', 2, 'semanas', '2026-11-15'),
        ('2027-01-31', 1, 'meses', '2027-02-28'),
        ('2026-10-30', 3, 'dias', '2026-11-02'),
    ]
    for desde, cada, unidad, esperado in casos_repeticion:
        obtenido = await nav.evaluar(f'calcularSiguienteFecha("{desde}", {{ cada: {cada}, unidad: "{unidad}" }})')
        comprobar(f'Siguiente fecha: {desde} cada {cada} {unidad} = {esperado}', obtenido == esperado, obtenido)


async def probar_orden_de_la_lista(nav):
    hoy = await nav.evaluar('obtenerHoy()')
    tareas = [
        {'id': 'a', 'titulo': 'Sin fecha', 'hecha': False},
        {'id': 'b', 'titulo': 'Futura', 'fecha': '2099-01-01', 'hecha': False},
        {'id': 'c', 'titulo': 'Vencida', 'fecha': '2000-01-01', 'hecha': False},
        {'id': 'd', 'titulo': 'Zeta de hoy', 'fecha': hoy, 'hecha': False},
        {'id': 'e', 'titulo': 'Alfa de hoy', 'fecha': hoy, 'hecha': False},
        {'id': 'f', 'titulo': 'Ya hecha', 'fecha': '2000-01-01', 'hecha': True},
    ]
    orden = await nav.evaluar(f'ordenarPendientes({json.dumps(tareas)}).map(t => t.id).join(",")')
    comprobar('Orden: vencidas, hoy (alfabético), futuras, sin fecha; sin hechas', orden == 'c,e,d,b,a', orden)


async def probar_validacion(nav):
    sin_titulo = await nav.evaluar('validarDatosTarea({ titulo: "  ", categoria: "hogar" }).map(e => e.campo).join()')
    comprobar('Validación: título vacío', sin_titulo == 'titulo', sin_titulo)
    repeticion_mala = await nav.evaluar('validarDatosTarea({ titulo: "x", categoria: "hogar", repetir: { cada: 0, unidad: "dias" } }).map(e => e.campo).join()')
    comprobar('Validación: repetir cada 0', repeticion_mala == 'repetir', repeticion_mala)
    categoria_mala = await nav.evaluar('validarDatosTarea({ titulo: "x", categoria: "nada" }).map(e => e.campo).join()')
    comprobar('Validación: categoría desconocida', categoria_mala == 'categoria', categoria_mala)


async def probar_hecha_y_deshacer(nav):
    # Tarea que no se repite: se marca y se desmarca
    await nav.evaluar('crearTarea({ titulo: "Simple", categoria: "otra", fecha: "2026-11-05" }, "2026-11-01").then(t => window.simple = t)')
    await nav.evaluar('marcarTareaHecha(simple.id, "2026-11-03").then(r => window.registroSimple = r)')
    hecha = await nav.evaluar('store.get("tasks", simple.id)')
    comprobar('No repetida: queda hecha a tiempo', hecha['hecha'] and hecha['fechaHecha'] == '2026-11-03' and hecha['aTiempo'] is True)
    await nav.evaluar('deshacerTareaHecha(registroSimple)')
    deshecha = await nav.evaluar('store.get("tasks", simple.id)')
    comprobar('No repetida: «Deshacer» solo la desmarca', not deshecha['hecha'] and 'fechaHecha' not in deshecha and deshecha['fecha'] == '2026-11-05')

    # Tarea repetida cada mes desde el 31 de enero
    total_antes = await nav.contar_tareas()
    await nav.evaluar('crearTarea({ titulo: "Mensual", categoria: "hogar", fecha: "2027-01-31", repetir: { cada: 1, unidad: "meses" } }, "2027-01-01").then(t => window.mensual = t)')
    await nav.evaluar('marcarTareaHecha(mensual.id, "2027-01-31").then(r => window.registroMensual = r)')
    original = await nav.evaluar('store.get("tasks", mensual.id)')
    copia = await nav.evaluar('store.get("tasks", registroMensual.copiaHechaId)')
    comprobar('Repetida: la original pasa al 28 feb', original['fecha'] == '2027-02-28' and not original['hecha'], original.get('fecha'))
    comprobar('Repetida: copia hecha con serieId y sin repetir',
              copia['hecha'] and copia['serieId'] == original['id'] and 'repetir' not in copia and copia['aTiempo'] is True)
    comprobar('Repetida: la copia hecha no sale en pendientes',
              await nav.evaluar('store.list("tasks").then(l => ordenarPendientes(l).some(t => t.id === registroMensual.copiaHechaId))') is False)
    await nav.evaluar('deshacerTareaHecha(registroMensual)')
    comprobar('Repetida: «Deshacer» borra la copia y devuelve la fecha',
              await nav.evaluar('store.get("tasks", registroMensual.copiaHechaId)') is None
              and await nav.evaluar('store.get("tasks", mensual.id).then(t => t.fecha)') == '2027-01-31'
              and await nav.contar_tareas() == total_antes + 1)  # solo queda «Mensual»; la copia se borró

    # Completada tarde: la siguiente fecha se cuenta desde el día en que se hace
    await nav.evaluar('crearTarea({ titulo: "Sabanas", categoria: "hogar", fecha: "2026-10-30", repetir: { cada: 3, unidad: "dias" } }, "2026-10-01").then(t => window.sabanas = t)')
    await nav.evaluar('marcarTareaHecha(sabanas.id, "2026-11-01").then(r => window.registroSabanas = r)')
    comprobar('Repetida tarde: siguiente desde el día hecho (1 nov + 3 = 4 nov)',
              await nav.evaluar('store.get("tasks", sabanas.id).then(t => t.fecha)') == '2026-11-04'
              and await nav.evaluar('store.get("tasks", registroSabanas.copiaHechaId).then(t => t.aTiempo)') is False)
    # Repetida sin fecha: empieza hoy
    comprobar('Repetida sin fecha empieza hoy',
              await nav.evaluar('crearTarea({ titulo: "Regar", categoria: "hogar", repetir: { cada: 5, unidad: "dias" } }).then(t => t.fecha)') == await nav.evaluar('obtenerHoy()'))


async def probar_formulario(nav, carpeta):
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(500)
    await nav.pulsar('main [data-accion=nueva-tarea]')
    comprobar('Sin fecha marcada, el campo de fecha no se ve', not await nav.se_ve('#campo-fecha'))
    comprobar('Con «No se repite», «Cada / Unidad» no se ve', not await nav.se_ve('#campo-repetir-otro'))
    comprobar('«Añadir tarea» de Hoy lleva al formulario del cajón', await nav.evaluar('document.activeElement.id') == 'nueva-titulo')
    comprobar('Solo hay un formulario de nueva tarea', await nav.evaluar('[...document.querySelectorAll("form")].filter(f => f.querySelector("[name=categoria]")).length') == 1)

    # Envío sin título: error visible junto al campo
    await nav.evaluar('document.querySelector("#form-nueva-tarea").requestSubmit()')
    await nav.esperar(200)
    comprobar('Sin título: error visible y foco en el campo',
              await nav.se_ve('#error-nueva-titulo')
              and await nav.evaluar('document.querySelector("#nueva-titulo").getAttribute("aria-invalid") === "true" && document.activeElement.id') == 'nueva-titulo')

    comprobar('«Es de clase» se ve con Estudios', await nav.se_ve('#campo-es-de-clase'))
    await nav.pulsar('#opciones-categoria input[value="hogar"]', 100)
    comprobar('«Es de clase» no se ve con Hogar', not await nav.se_ve('#campo-es-de-clase'))

    # «Otro…» con un número no válido
    await nav.evaluar('const f = document.querySelector("#form-nueva-tarea"); f.elements.titulo.value = "Prueba"; f.elements.repetir.value = "otro"; f.elements.repetir.dispatchEvent(new Event("change", { bubbles: true })); f.elements.repetirCada.value = "0"; f.requestSubmit()')
    await nav.esperar(200)
    comprobar('«Otro…» con 0: error y foco en el número',
              await nav.se_ve('#campo-repetir-otro') and await nav.se_ve('#error-nueva-repetir')
              and await nav.evaluar('document.activeElement.id') == 'nueva-repetir-cada')

    # Alta correcta: Hogar, con fecha de hoy, cada 5 días
    await nav.evaluar('''(() => {
        const f = document.querySelector("#form-nueva-tarea");
        f.elements.titulo.value = "Fregar el suelo";
        f.elements.repetir.value = "5-dias";
        f.elements.conFecha.click();
        f.requestSubmit();
    })()''')
    await nav.esperar(600)
    nueva = await nav.evaluar('store.list("tasks").then(l => l.find(t => t.titulo === "Fregar el suelo"))')
    hoy = await nav.evaluar('obtenerHoy()')
    comprobar('Alta: guardada con categoría, fecha, repetición y origen «mia»',
              nueva and nueva['categoria'] == 'hogar' and nueva['fecha'] == hoy and nueva['repetir'] == {'cada': 5, 'unidad': 'dias'} and nueva['origen'] == 'mia', str(nueva))
    comprobar('Notificación sin acción: el botón no se ve', not await nav.se_ve('#notificacion-accion'))
    comprobar('Alta: sale en la lista de pendientes', 'Fregar el suelo' in await nav.texto('#lista-pendientes'))
    comprobar('Alta: formulario limpio, conserva la categoría',
              await nav.evaluar('document.querySelector("#nueva-titulo").value === "" && document.querySelector("#form-nueva-tarea").elements.categoria.value') == 'hogar')
    await nav.captura(os.path.join(carpeta, 'hoy-cajon-formulario.png'))

    # Marcar desde la lista y deshacer desde la notificación
    selector_casilla = f'#lista-pendientes input[data-tarea-id="{nueva["id"]}"]'
    await nav.pulsar(selector_casilla, 600)
    comprobar('Marcar en la lista: crea la copia hecha y la tarea avanza 5 días',
              await nav.evaluar(f'store.get("tasks", "{nueva["id"]}").then(t => t.fecha)') == await nav.evaluar('sumarDias(obtenerHoy(), 5)')
              and await nav.evaluar(f'store.list("tasks").then(l => l.some(t => t.serieId === "{nueva["id"]}" && t.hecha))'))
    comprobar('Aparece «Deshacer»', await nav.se_ve('#notificacion-accion') and await nav.texto('#notificacion-accion') == 'Deshacer')
    await nav.pulsar('#notificacion-accion', 600)
    comprobar('«Deshacer» desde la notificación',
              await nav.evaluar(f'store.get("tasks", "{nueva["id"]}").then(t => t.fecha)') == hoy
              and not await nav.evaluar(f'store.list("tasks").then(l => l.some(t => t.serieId === "{nueva["id"]}"))'))

    # En Hogar el formulario abre con Hogar marcado
    await nav.evaluar('location.hash = "#estudios"')
    await nav.esperar(300)
    await nav.evaluar('location.hash = "#hogar/tareas"')
    await nav.esperar(400)
    comprobar('En Hogar, categoría Hogar preseleccionada', await nav.evaluar('document.querySelector("#form-nueva-tarea").elements.categoria.value') == 'hogar')


# ---------------------------------------------------------------------------
# Etapa 2b: calendario y filtros del cajón
# ---------------------------------------------------------------------------

async def probar_semanas_del_mes(nav):
    # 1 feb 2027 es lunes y febrero tiene 28 días: 4 semanas justas
    febrero = await nav.evaluar('calcularSemanasDelMes("2027-02")')
    comprobar('Calendario: febrero 2027 = 4 semanas, empieza en lunes', len(febrero) == 4 and febrero[0][0] == '2027-02-01' and febrero[3][6] == '2027-02-28')
    # 1 nov 2026 es domingo: 6 huecos antes; 30 días → 6 semanas
    noviembre = await nav.evaluar('calcularSemanasDelMes("2026-11")')
    comprobar('Calendario: noviembre 2026 empieza en domingo (6 huecos)', noviembre[0][:6] == [None] * 6 and noviembre[0][6] == '2026-11-01' and len(noviembre) == 6)
    # Mes de 31 días que acaba en domingo: sin huecos al final
    mayo = await nav.evaluar('calcularSemanasDelMes("2027-05")')
    comprobar('Calendario: mayo 2027 (31 días) acaba en lunes 31', mayo[-1][0] == '2027-05-31' and mayo[-1][1:] == [None] * 6)
    semana = await nav.evaluar('calcularSemana("2026-11-01")')
    comprobar('Semana de un domingo: del lunes anterior a ese domingo', semana[0] == '2026-10-26' and semana[6] == '2026-11-01', str(semana))


async def probar_calendario_y_filtros(nav):
    await nav.evaluar('location.hash = "#hoy/ahora"')   # El cajón del calendario está abierto en Ahora (en Semana se cierra)
    await nav.esperar(500)
    hoy = await nav.evaluar('obtenerHoy()')
    comprobar('Calendario: título del mes de hoy', await nav.texto('#titulo-calendario') == await nav.evaluar('formatearMes(obtenerHoy().slice(0, 7))'))
    comprobar('Calendario: hoy marcado con borde y texto «hoy»',
              await nav.evaluar(f'(b => b.classList.contains("es-hoy") && b.getAttribute("aria-label").includes(", hoy"))(document.querySelector(\'.dia-calendario[data-dia="{hoy}"]\'))'))
    pequenos = await nav.evaluar(f'[...document.querySelectorAll(".dia-calendario")].filter(b => b.getBoundingClientRect().height < {TOQUE_MINIMO_PX}).length')
    comprobar(f'Calendario: días de al menos {TOQUE_MINIMO_PX} px de alto', pequenos == 0, f'{pequenos} pequeños')

    # Día con examen: se ve en el mes que toque
    fecha_examen = await nav.evaluar('store.get("tasks", "t03").then(t => t.fecha)')
    await nav.evaluar(f'estadoCajon.mesVisible = "{fecha_examen[:7]}"; pintarCajon()')
    await nav.esperar(300)
    selector_dia = f'.dia-calendario[data-dia="{fecha_examen}"]'
    comprobar('Calendario: el día del examen lleva rombo y lo dice en texto',
              await nav.evaluar(f'!!document.querySelector(\'{selector_dia} .senal-examen\')')
              and 'examen' in await nav.evaluar(f'document.querySelector(\'{selector_dia}\').getAttribute("aria-label")'))

    # Pulsar el día filtra la lista y conserva el foco
    await nav.evaluar(f'document.querySelector(\'{selector_dia}\').focus()')
    await nav.pulsar(selector_dia, 400)
    esperadas = await nav.evaluar(f'leerTareasYPasos().then(l => ordenarPendientes(l).filter(t => t.fecha === "{fecha_examen}").length)')
    comprobar('Pulsar un día: solo sus pendientes', await nav.evaluar('document.querySelectorAll("#lista-pendientes .fila-tarea").length') == esperadas and await nav.se_ve('#filtro-dia'), str(esperadas))
    comprobar('Pulsar un día: queda marcado y conserva el foco',
              await nav.evaluar(f'document.querySelector(\'{selector_dia}\').getAttribute("aria-pressed")') == 'true'
              and await nav.evaluar('document.activeElement.dataset.claveFoco') == f'dia-{fecha_examen}')
    await nav.pulsar('[data-accion="quitar-filtro-dia"]', 400)
    total = await nav.evaluar('leerTareasYPasos().then(l => ordenarPendientes(l).length)')
    comprobar('«Quitar filtro» vuelve a todas', await nav.evaluar('document.querySelectorAll("#lista-pendientes .fila-tarea").length') == total and not await nav.se_ve('#filtro-dia'))

    await nav.pulsar('[data-filtro="sin-fecha"]', 400)
    textos = await nav.evaluar('[...document.querySelectorAll("#lista-pendientes .fila-tarea-detalles")].map(e => e.textContent)')
    comprobar('Filtro «Sin fecha»', len(textos) > 0 and all('Sin fecha' in t for t in textos), str(len(textos)))
    await nav.pulsar('[data-filtro="con-fecha"]', 400)
    textos = await nav.evaluar('[...document.querySelectorAll("#lista-pendientes .fila-tarea-detalles")].map(e => e.textContent)')
    comprobar('Filtro «Con fecha»', len(textos) > 0 and not any('Sin fecha' in t for t in textos), str(len(textos)))
    comprobar('El filtro elegido se marca con aria-pressed', await nav.evaluar('document.querySelector(\'[data-filtro="con-fecha"]\').getAttribute("aria-pressed")') == 'true')
    await nav.pulsar('[data-filtro="todas"]', 300)

    # Navegar entre meses y volver
    await nav.pulsar('[data-accion="mes-actual"]', 300)
    mes_hoy = await nav.texto('#titulo-calendario')
    await nav.pulsar('[data-accion="mes-siguiente"]', 300)
    siguiente = await nav.texto('#titulo-calendario')
    await nav.pulsar('[data-accion="mes-anterior"]', 300)
    await nav.pulsar('[data-accion="mes-anterior"]', 300)
    anterior = await nav.texto('#titulo-calendario')
    await nav.pulsar('[data-accion="mes-actual"]', 300)
    comprobar('Meses: siguiente, anterior y «Hoy»',
              siguiente == await nav.evaluar('formatearMes(sumarMesesAMes(obtenerHoy().slice(0, 7), 1))')
              and anterior == await nav.evaluar('formatearMes(sumarMesesAMes(obtenerHoy().slice(0, 7), -1))')
              and await nav.texto('#titulo-calendario') == mes_hoy)

    # Atajo ← / →: cambian de mes con el foco en el calendario; en un campo de texto no
    await nav.evaluar('document.querySelector("[data-accion=mes-siguiente]").focus()')
    await pulsar_tecla(nav, 'ArrowRight', 39)
    comprobar('Calendario: → pasa al mes siguiente y el foco queda en su flecha',
              await nav.texto('#titulo-calendario') == siguiente and await nav.evaluar('document.activeElement.dataset.accion') == 'mes-siguiente')
    await pulsar_tecla(nav, 'ArrowLeft', 37)
    comprobar('Calendario: ← vuelve al mes anterior', await nav.texto('#titulo-calendario') == mes_hoy)
    await nav.evaluar('(() => { const campo = document.createElement("input"); campo.type = "text"; campo.id = "campo-prueba-flechas"; document.querySelector("#calendario-cajon").append(campo); campo.focus(); })()')
    await pulsar_tecla(nav, 'ArrowRight', 39)
    comprobar('Calendario: → en un campo de texto no cambia el mes', await nav.texto('#titulo-calendario') == mes_hoy)
    await nav.evaluar('document.querySelector("#campo-prueba-flechas").remove(); 0')
    await nav.pulsar('[data-accion="mes-actual"]', 300)  # el mes elegido a mano ya no sigue al día simulado

    # Día simulado: el calendario sigue a obtenerHoy()
    await nav.evaluar('simularHoy("2027-02-10")')
    await nav.esperar(400)
    comprobar('Con un día simulado, el calendario enseña su mes',
              await nav.texto('#titulo-calendario') == 'Febrero 2027' and await nav.evaluar('document.querySelectorAll("#calendario-dias tr").length') == 4)
    await nav.evaluar('simularHoy(null)')
    await nav.esperar(400)


# ---------------------------------------------------------------------------
# Ajustes tras la 4a: aviso al completar el último paso y pestaña del cajón cerrado
# ---------------------------------------------------------------------------

ANCHOS_PESTANA = [1280, 900]
PAGINAS_PRINCIPALES = ['hoy', 'estudios', 'proyectos', 'hogar']


async def medir_pestana(nav):
    """Devuelve la pestaña del cajón cerrado y cuántos elementos del contenido quedan debajo de ella."""
    return await nav.evaluar('''(() => {
        const pestana = document.querySelector("#pestana-cajon");
        const caja = pestana.getBoundingClientRect();
        const visibles = [...document.querySelectorAll("main *")].filter(e => e.getClientRects().length > 0);
        const debajo = visibles.filter(e => {
            const r = e.getBoundingClientRect();
            return r.width > 1 && r.right > caja.left + 0.5;
        }).map(e => e.className || e.tagName);
        return { visible: caja.width > 0, ancho: caja.width, alto: caja.height, debajo: debajo.slice(0, 5), cuantos: debajo.length,
                 scroll: document.documentElement.scrollWidth > window.innerWidth };
    })()''')


async def cerrar_cajon_si_abierto(nav):
    if not await nav.evaluar('document.querySelector("#cajon").hidden'):
        await nav.pulsar('#cerrar-cajon', 300)


async def probar_pestana_cajon(nav, carpeta):
    for ancho in ANCHOS_PESTANA:
        await nav.enviar('Emulation.setDeviceMetricsOverride', width=ancho, height=ALTO_ESCRITORIO, deviceScaleFactor=1, mobile=False)
        await nav.esperar(300)
        for pagina in PAGINAS_PRINCIPALES:
            await nav.evaluar(f'location.hash = "#{pagina}"')
            await nav.esperar(700)
            await cerrar_cajon_si_abierto(nav)
            medida = await medir_pestana(nav)
            comprobar(f'Pestaña cerrada a {ancho} px en {pagina}: no tapa nada y sin scroll horizontal',
                      medida['visible'] and medida['cuantos'] == 0 and not medida['scroll'], str(medida))
        comprobar(f'Pestaña a {ancho} px: al menos {TOQUE_MINIMO_PX} px', medida['ancho'] >= TOQUE_MINIMO_PX and medida['alto'] >= TOQUE_MINIMO_PX, str(medida))
        if ancho == ANCHOS_PESTANA[0]:
            await nav.captura(os.path.join(carpeta, 'pestana-cerrada.png'))
        # Con teclado: foco en la pestaña y Enter abre el cajón
        await nav.evaluar('document.querySelector("#pestana-cajon").focus()')
        comprobar(f'Pestaña a {ancho} px: recibe el foco con teclado', await nav.evaluar('document.activeElement.id') == 'pestana-cajon')
        for tipo in ['keyDown', 'keyUp']:
            await nav.enviar('Input.dispatchKeyEvent', type=tipo, key='Enter', code='Enter', windowsVirtualKeyCode=13, text='\r' if tipo == 'keyDown' else '')
        await nav.esperar(400)
        comprobar(f'Pestaña a {ancho} px: Enter abre el cajón', await nav.evaluar('!document.querySelector("#cajon").hidden'))
        await nav.pulsar('#cerrar-cajon', 300)

    await nav.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
    await nav.esperar(300)
    for pagina in PAGINAS_PRINCIPALES:
        await nav.evaluar(f'location.hash = "#{pagina}"')
        await nav.esperar(700)
        ancho_pagina = await nav.evaluar('document.documentElement.scrollWidth')
        comprobar(f'A {ANCHO_MOVIL} px en {pagina}: sin pestaña (barra inferior) y sin scroll horizontal',
                  ancho_pagina <= ANCHO_MOVIL and not await nav.se_ve('#pestana-cajon') and await nav.se_ve('#abrir-hoja'), str(ancho_pagina))
    await nav.enviar('Emulation.clearDeviceMetricsOverride')


async def probar_lectores_fuentes(nav):
    celdas = await nav.evaluar('separarCeldasPegadas("Asignatura\\tAsunto\\tFecha\\r\\nMatemáticas\\tTest\\t06/11/2026\\r\\n")')
    comprobar('Pegado del Excel: tabuladores y saltos de Windows', celdas == [['Asignatura', 'Asunto', 'Fecha'], ['Matemáticas', 'Test', '06/11/2026']], str(celdas))
    csv = await nav.evaluar('separarCeldasPegadas(\'Asignatura;Asunto;Fecha\\nMatemáticas;"Test; parte ""A""";06/11/2026\')')
    comprobar('.csv con «;» y comillas', csv[1] == ['Matemáticas', 'Test; parte "A"', '06/11/2026'], str(csv))
    comas = await nav.evaluar('separarCeldasPegadas("Asignatura,Asunto,Fecha\\nBIO,Cuestionario,13/11/2026")')
    comprobar('.csv con comas', comas[1] == ['BIO', 'Cuestionario', '13/11/2026'], str(comas))

    for valor, esperado in [('"06/11/2026"', '2026-11-06'), ('"6/11/2026"', '2026-11-06'), ('"2026-11-06"', '2026-11-06'),
                            ('"45962"', '2025-11-01'), ('45962', '2025-11-01'), ('46332.5', '2026-11-06'),
                            ('"31/02/2026"', None), ('""', None), ('"mañana"', None), ('null', None), ('"12"', None)]:
        obtenido = await nav.evaluar(f'leerFechaExcel({valor})')
        comprobar(f'Fecha del Excel {valor} = {esperado}', obtenido == esperado, str(obtenido))

    filas = await nav.evaluar(f'interpretarFilasAgenda(separarCeldasPegadas({json.dumps(leer_fichero_ejemplo("agenda-ejemplo.txt"))}))')
    comprobar('Agenda de ejemplo: 8 filas (sin cabecera ni filas «Ya pasó» vacías)', len(filas) == 8, str(len(filas)))
    comprobar('Agenda: primera fila bien leída', filas[0] == {'asignatura': 'Matemáticas', 'titulo': 'Trabajo Evaluable (Fracciones)', 'fecha': '2026-10-30'})
    comprobar('Agenda: la fila sin fecha se conserva con fecha vacía', {'asignatura': 'Biología', 'titulo': 'Presentación de ecosistemas', 'fecha': None} in filas)
    serie = await nav.evaluar('interpretarFilasAgenda([["Matemáticas", "Test", 46332], ["", "", "", "Ya pasó"]])')
    comprobar('Agenda: fecha como número de serie (lo que puede dar el conector)', serie == [{'asignatura': 'Matemáticas', 'titulo': 'Test', 'fecha': '2026-11-06'}], str(serie))

    eventos = await nav.evaluar(f'leerCalendarioICS({json.dumps(leer_fichero_ejemplo("canvas-ejemplo.ics"))})')
    comprobar('.ics de ejemplo: 4 eventos', len(eventos) == 4)
    comprobar('.ics: curso entre corchetes y línea partida', eventos[1]['curso'] == 'Curso de Iniciación a la Fotografía (miércoles)' and eventos[1]['titulo'] == 'Entregable Sesión 3 · Retrato en exteriores', str(eventos[1]))
    hora_local = await nav.evaluar('fechaAISO(new Date(Date.UTC(2026, 10, 10, 22, 59, 0)))')
    comprobar('.ics: escapes («\\,») y hora UTC pasada a hora local', eventos[2]['titulo'] == 'Actividad 3, escalas mayores' and eventos[2]['fecha'] == hora_local and eventos[2]['idFuente'] == 'evento-ejemplo-3', str(eventos[2]))
    comprobar('.ics: no guarda ningún enlace', all(set(e.keys()) == {'idFuente', 'curso', 'titulo', 'fecha'} for e in eventos))

    for nombre, fuente, esperado in [('Biología', 'excel', 'biologia'), ('BIO', 'excel', 'biologia'), ('FIL', 'excel', 'filosofia'),
                                     ('02 Música', 'canvas', 'musica'), ('Química', 'excel', None)]:
        obtenido = await nav.evaluar(f'store.list("asignaturas").then(a => asignaturaDeFuente({json.dumps(nombre)}, "{fuente}", a))')
        comprobar(f'Asignatura de «{nombre}» ({fuente}) = {esperado}', obtenido == esperado, str(obtenido))
    for titulo, fuente, esperado in [('Test Tema 2.1 Final', 'excel', {'tipo': 'examen', 'evaluable': True}),
                                     ('Trabajo Evaluable (Comentario)', 'excel', {'tipo': 'entrega', 'evaluable': True}),
                                     ('Repasar apuntes', 'excel', {'tipo': 'tarea', 'evaluable': False}),
                                     ('Actividad 3', 'canvas', {'tipo': 'entrega', 'evaluable': True})]:
        comprobar(f'Tipo de «{titulo}» ({fuente})', await nav.evaluar(f'deducirTipoYEvaluable({json.dumps(titulo)}, "{fuente}")') == esperado)


JS_POSICION_Y_FOCO = '''(() => ({ y: Math.round(window.scrollY), etiqueta: document.activeElement.tagName,
    enTitulo: document.activeElement === document.querySelector("#contenido h1"), titulo: document.querySelector("#contenido h1")?.textContent || "" }))()'''
DESPLAZAMIENTO_PRUEBA_PX = 900  # Lo que se baja antes de cambiar de página


async def bajar_en(nav, ruta):
    """Abre una ruta y baja por la página; devuelve hasta dónde llegó."""
    await nav.evaluar(f'location.hash = "{ruta}"')
    await nav.esperar(700)
    await nav.evaluar(f'window.scrollTo(0, {DESPLAZAMIENTO_PRUEBA_PX})')
    await nav.esperar(200)
    return await nav.evaluar('Math.round(window.scrollY)')


async def probar_cambio_de_pagina(nav):
    """Arreglo 3: al cambiar de página la vista va arriba, con el foco en el título y sin salto; lo demás no se mueve."""
    # Desde abajo de una página, con el menú (como una persona) o con un enlace a Ajustes
    saltos = [('#estudios/fuentes', 'proyectos', 'Proyectos'), ('#proyectos', 'hogar', 'Hogar'), ('#hogar', 'hoy', None), ('#hoy', 'estudios', 'Estudios')]
    for desde, a, titulo in saltos:
        bajado = await bajar_en(nav, desde)
        await nav.evaluar(f'document.querySelector(\'.menu-principal a[data-pagina="{a}"]\').click()')
        await nav.esperar(700)
        estado = await nav.evaluar(JS_POSICION_Y_FOCO)
        comprobar(f'De {desde} (bajada {bajado} px) a #{a} con el menú: arriba del todo y el foco en su título',
                  bajado > 0 and estado['y'] == 0 and estado['enTitulo'] and (titulo is None or estado['titulo'] == titulo), str(estado))
    bajado = await bajar_en(nav, '#estudios/fuentes')
    await nav.evaluar('location.hash = "#ajustes/estudios"')
    await nav.esperar(700)
    estado = await nav.evaluar(JS_POSICION_Y_FOCO)
    comprobar('De Estudios (bajada) a Ajustes: arriba del todo y el foco en «Ajustes»', bajado > 0 and estado['y'] == 0 and estado['enTitulo'] and estado['titulo'] == 'Ajustes', str(estado))

    # Repintar por un cambio de datos no mueve la página (I-02)
    bajado = await bajar_en(nav, '#estudios/fuentes')
    tarea = await nav.evaluar('crearTarea({ titulo: "Para repintar", categoria: "estudios" })')
    await nav.esperar(700)
    estado = await nav.evaluar(JS_POSICION_Y_FOCO)
    comprobar('Repintado por un cambio de datos: la página no se mueve', bajado > 0 and estado['y'] == bajado and not estado['enTitulo'], f'{bajado} → {estado}')
    await nav.evaluar(f'store.remove("tasks", "{tarea["id"]}")')
    await nav.esperar(500)

    # Los saltos dentro de la misma página siguen yendo a su sitio
    await abrir_subpestana_estudios(nav, 'semana')
    await nav.evaluar('window.scrollTo(0, 0)')
    await nav.pulsar('[data-accion="ir-a-fuentes"]', 600)
    estado = await nav.evaluar(JS_POSICION_Y_FOCO)
    # 7d: «Estado de las fuentes» es lo primero de su subpestaña, así que ya se ve sin bajar (y puede ser 0): lo que importa es
    # que el foco va al título del bloque y no al de la página
    comprobar('Salto dentro de la página (línea de estado → Estado de las fuentes): baja y no vuelve arriba',
              not estado['enTitulo'] and await nav.evaluar('document.activeElement.id') == 'titulo-fuentes', str(estado))

    # En el móvil, igual
    await nav.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
    bajado = await bajar_en(nav, '#estudios/fuentes')
    await nav.evaluar('document.querySelector(\'.menu-principal a[data-pagina="hogar"]\').click()')
    await nav.esperar(700)
    estado = await nav.evaluar(JS_POSICION_Y_FOCO)
    comprobar('Móvil: de Estudios (bajada) a Hogar: arriba del todo y el foco en su título', bajado > 0 and estado['y'] == 0 and estado['enTitulo'], str(estado))
    await nav.enviar('Emulation.clearDeviceMetricsOverride')
    await nav.evaluar('location.hash = "#hoy"; window.scrollTo(0, 0)')
    await nav.esperar(600)


# Dónde sale una tarea de Estudios (cada sitio en su subpestaña) y desde dónde se lee
SITIOS_DE_UNA_TAREA_ESTUDIOS = ['[data-lista=tareas-estudios]', '[aria-labelledby=titulo-proximos-estudios]', '[aria-labelledby=titulo-examenes]', '#lista-pendientes']
SUBPESTANA_DE_CADA_SITIO_ESTUDIOS = {'[aria-labelledby=titulo-proximos-estudios]': 'semana', '[aria-labelledby=titulo-examenes]': 'semana'}


async def texto_de_estudios(nav, selector):
    """Texto de un bloque de Estudios, abriendo antes la subpestaña donde vive (el cajón sale en todas)."""
    await abrir_subpestana_estudios(nav, SUBPESTANA_DE_CADA_SITIO_ESTUDIOS.get(selector, 'tareas'), 800)
    return await texto_de(nav, selector)


async def leer_cifras_estudios(nav):
    """Cifras de «Cumplir a tiempo» y «Entregas por semana», que viven en la subpestaña Progreso."""
    await abrir_subpestana_estudios(nav, 'progreso', 800)
    return await nav.evaluar(JS_CIFRAS_ESTADISTICAS)


JS_CIFRAS_ESTADISTICAS = '''(() => {
    const suma = (selector) => [...document.querySelectorAll(selector)].flatMap(e => (e.textContent.match(/\\d+/g) || []).map(Number)).reduce((a, b) => a + b, 0);
    return { cumplir: suma("[aria-labelledby=titulo-cumplir] p:nth-of-type(3)"), entregas: suma("[aria-labelledby=titulo-entregas-semana] td") };
})()'''


async def comprobar_botones_de_fila(nav, nombre, selector_botones, ancho):
    """Los botones de las filas miden 44 px de alto como mínimo y no se salen del ancho (sin scroll horizontal)."""
    medidas = await nav.evaluar(f'''[...document.querySelectorAll({json.dumps(selector_botones)})].filter(b => b.getClientRects().length)
        .map(b => {{ const r = b.getBoundingClientRect(); return {{ alto: r.height, derecha: r.right }}; }})''')
    pagina = await nav.evaluar('document.documentElement.scrollWidth')
    comprobar(f'{nombre}: botones de cada fila de {TOQUE_MINIMO_PX} px o más, dentro de la pantalla y sin scroll horizontal',
              medidas and all(m['alto'] >= TOQUE_MINIMO_PX - 0.5 and m['derecha'] <= ancho + 0.5 for m in medidas) and pagina <= ancho,
              f'{len(medidas)} botones · {[m for m in medidas if m["alto"] < TOQUE_MINIMO_PX - 0.5 or m["derecha"] > ancho + 0.5][:3]} · página {pagina}')


async def probar_borrar_y_descartar(nav, ultima_lectura_excel):
    """Arreglo 4: borrar las tareas propias (con «Deshacer») y descartar las del Excel o Canvas (recuperables)."""
    dia = DIA_AGENDA_EJEMPLO
    await nav.evaluar(f'simularHoy("{dia}")')
    copia = await guardar_colecciones(nav)
    await leer_agenda(nav, ultima_lectura_excel)

    # Borrar una tuya desde el cajón: estaba en el foco de hoy, vinculada a un proyecto y en «¿Es la misma tarea?»
    propia = await nav.evaluar(f'crearTarea({{ titulo: "Propia para borrar", categoria: "otra", fecha: "{dia}" }})')
    test = await tarea_por_titulo(nav, 'Test Tema 2.1 Final')
    await nav.evaluar(f'''guardarFocoDelDia("{propia["id"]}")
        .then(() => store.get("proyectos", "revista")).then(p => store.set("proyectos", p.id, {{ ...p, tareaEstudiosId: "{propia["id"]}" }}))
        .then(() => store.set("tasks", "{test["id"]}", {{ ...{json.dumps(test)}, posibleMismaQue: "{propia["id"]}" }}))''')
    await nav.evaluar('location.hash = "#hoy/ahora"')
    await nav.esperar(800)
    await elegir_para_hoy(nav, propia['id'])
    antes = await nav.evaluar(f'store.get("tasks", "{propia["id"]}")')
    comprobar('Antes de borrar: es el foco de hoy y sale en «Para hoy»', 'Propia para borrar' in await texto_de(nav, '[aria-labelledby=titulo-foco]')
              and 'Propia para borrar' in await texto_de(nav, '[data-lista=para-hoy]'))
    comprobar('«Para hoy» sigue limpio: sin «Borrar» ni «Descartar»',
              await nav.evaluar('document.querySelectorAll("[data-lista=para-hoy] [data-accion=borrar-tarea-propia], [data-lista=para-hoy] [data-accion=descartar-tarea]").length') == 0)
    boton = f'#lista-pendientes [data-accion="borrar-tarea-propia"][data-tarea="{propia["id"]}"]'
    alto = await nav.evaluar(f'document.querySelector({json.dumps(boton)})?.getBoundingClientRect().height || 0')
    comprobar(f'Cajón: la tarea tuya lleva «Borrar» de {TOQUE_MINIMO_PX} px o más', alto >= TOQUE_MINIMO_PX - 0.5, str(alto))
    await pulsar_si_hay(nav, boton)
    comprobar('Borrar la tuya: desaparece del Store, del cajón y de «Para hoy»', await nav.evaluar(f'store.get("tasks", "{propia["id"]}")') is None
              and 'Propia para borrar' not in await texto_de(nav, '#lista-pendientes') and 'Propia para borrar' not in await texto_de(nav, '[data-lista=para-hoy]'))
    comprobar('Borrar: aviso con «Deshacer»', 'borrada' in await nav.texto('#notificacion-texto') and await nav.texto('#notificacion-accion') == 'Deshacer'
              and await nav.se_ve('#notificacion-accion'))
    foco = await nav.evaluar('store.list("foco").then(l => l.filter(f => f.tareaElegidaId === ' + json.dumps(propia['id']) + ' || f.tareaPropuestaId === ' + json.dumps(propia['id']) + ').length)')
    comprobar('Borrar la del foco de hoy: el foco no queda roto (ninguno apunta a ella y Hoy propone otra)', foco == 0
              and 'Propia para borrar' not in await texto_de(nav, '[aria-labelledby=titulo-foco]') and await nav.se_ve('[aria-labelledby=titulo-foco]'), str(foco))
    comprobar('Borrar: sin referencias rotas en el proyecto ni en «¿Es la misma tarea?»',
              'tareaEstudiosId' not in await nav.evaluar('store.get("proyectos", "revista")')
              and 'posibleMismaQue' not in await nav.evaluar(f'store.get("tasks", "{test["id"]}")'))
    comprobar('Borrar: sale de «Para hoy» también en el Store (regla 7 de la Etapa 5)',
              await nav.evaluar(f'store.list("paraHoy").then(l => l.some(d => d.refId === "{propia["id"]}"))') is False)
    await pulsar_si_hay(nav, '#notificacion-accion')
    comprobar('«Deshacer»: vuelve también a «Para hoy»', await nav.evaluar(f'store.list("paraHoy").then(l => l.some(d => d.refId === "{propia["id"]}"))') is True)
    comprobar('«Deshacer»: la tarea vuelve tal cual, con su foco, su proyecto y su sugerencia',
              await nav.evaluar(f'store.get("tasks", "{propia["id"]}")') == antes
              and await nav.evaluar(f'store.get("foco", obtenerHoy()).then(f => f && f.tareaElegidaId)') == propia['id']
              and await nav.evaluar('store.get("proyectos", "revista").then(p => p.tareaEstudiosId)') == propia['id']
              and await nav.evaluar(f'store.get("tasks", "{test["id"]}").then(t => t.posibleMismaQue)') == propia['id']
              and 'Propia para borrar' in await texto_de(nav, '[aria-labelledby=titulo-foco]'))
    await nav.evaluar(f'store.get("tasks", "{test["id"]}").then(t => {{ delete t.posibleMismaQue; return store.set("tasks", t.id, t); }})')

    # Borrar desde «Editar» y desde la fila de Estudios (con su nota) y de Hogar
    estudios = await nav.evaluar(f'crearTarea({{ titulo: "Propia de Estudios", categoria: "estudios", asignatura: "matematicas", fecha: "{dia}", evaluable: true }})')
    await nav.evaluar(f'guardarNotaDeTarea("{estudios["id"]}", 80)')
    await nav.evaluar('estadoEstudios.filtroTareas = FILTRO_ESTUDIOS_INICIAL; estadoEstudios.asignatura = null; location.hash = "#estudios/tareas"')
    await nav.esperar(800)
    await pulsar_si_hay(nav, f'[data-lista=tareas-estudios] .acciones-fila [data-accion="borrar-tarea-propia"][data-tarea="{estudios["id"]}"]')
    comprobar('Estudios: «Borrar» en la fila quita la tarea y su nota', await nav.evaluar(f'store.get("tasks", "{estudios["id"]}")') is None
              and await nav.evaluar(f'store.list("notas").then(l => l.some(n => n.tareaId === "{estudios["id"]}"))') is False)
    await pulsar_si_hay(nav, '#notificacion-accion')
    comprobar('Estudios: «Deshacer» devuelve la tarea y su nota', await nav.evaluar(f'store.get("tasks", "{estudios["id"]}")') is not None
              and await nav.evaluar(f'store.list("notas").then(l => l.find(n => n.tareaId === "{estudios["id"]}")?.notaDecimas)') == 80)
    hogar = await nav.evaluar('crearTarea({ titulo: "Propia de Hogar", categoria: "hogar" })')
    await nav.evaluar('location.hash = "#hogar/tareas"')   # Las tareas del hogar están en su subpestaña
    await nav.esperar(800)
    await pulsar_si_hay(nav, f'[data-accion="editar-tarea"][data-tarea-editar="{hogar["id"]}"]', 500)
    await pulsar_si_hay(nav, '[data-formulario=editar-tarea] [data-accion="borrar-tarea-propia"]')
    comprobar('Hogar: «Borrar» dentro de «Editar», sin diálogo y con «Deshacer»', await nav.evaluar(f'store.get("tasks", "{hogar["id"]}")') is None
              and not await dialogo_abierto(nav) and await nav.se_ve('#notificacion-accion')
              and not await nav.evaluar('!!document.querySelector("[data-formulario=editar-tarea]")'))

    # Descartar dos del Excel desde Estudios: una pendiente y una hecha (ninguna debe contar ya en las estadísticas)
    pendiente = await tarea_por_titulo(nav, 'Test Tema 2.1 Final')
    hecha = await tarea_por_titulo(nav, 'Test Tema 1.3 Final')
    await nav.evaluar(f'''Promise.all([{json.dumps(pendiente)}, {json.dumps(hecha)}].map(t => store.set("tasks", t.id, {{ ...t, evaluable: true, tipo: "examen" }})))
        .then(() => marcarTareaHecha("{hecha["id"]}"))''')
    await nav.evaluar('location.hash = "#hoy/semana"')
    await nav.esperar(800)
    semana_antes = await nav.evaluar(JS_HECHAS_SEMANA)
    cifras_antes = await leer_cifras_estudios(nav)
    comprobar('Antes de descartar: sale en la lista, en Próximos días, en Exámenes y en el cajón',
              all([pendiente['titulo'] in await texto_de_estudios(nav, s) for s in SITIOS_DE_UNA_TAREA_ESTUDIOS]))
    await abrir_subpestana_estudios(nav, 'tareas')
    hay = await pulsar_si_hay(nav, f'[data-lista=tareas-estudios] [data-accion="descartar-tarea"][data-tarea="{pendiente["id"]}"]')
    comprobar('Excel: «Descartar» (no «Borrar») en su fila', hay and not await nav.evaluar(f'!!document.querySelector(\'[data-accion="borrar-tarea-propia"][data-tarea="{hecha["id"]}"]\')'))
    comprobar('Descartar: aviso con «Deshacer» al momento', 'Descartada' in await nav.texto('#notificacion-texto') and await nav.se_ve('#notificacion-accion'))
    await pulsar_si_hay(nav, f'[data-lista=hechas-estudios] [data-accion="descartar-tarea"][data-tarea="{hecha["id"]}"]')  # Las hechas van en su tarjeta (plegada: el clic funciona igual)
    guardadas = await nav.evaluar(f'Promise.all(["{pendiente["id"]}", "{hecha["id"]}"].map(id => store.get("tasks", id)))')
    comprobar('Descartar: no se borra, se marca descartada (con su día)', all(t and t.get('descartada') is True and t.get('descartadaEl') == dia for t in guardadas), str(guardadas))
    comprobar('Descartada: no sale en la lista, ni en Próximos días, ni en Exámenes, ni en el cajón',
              all([pendiente['titulo'] not in await texto_de_estudios(nav, s) for s in SITIOS_DE_UNA_TAREA_ESTUDIOS]))
    cifras = await leer_cifras_estudios(nav)
    comprobar('Descartadas: no cuentan en «Cumplir a tiempo» (la hecha tampoco) ni en «Entregas por semana»',
              cifras['cumplir'] == cifras_antes['cumplir'] - 1 and cifras['entregas'] == cifras_antes['entregas'] - 2, f'{cifras_antes} → {cifras}')
    await nav.evaluar('location.hash = "#hoy/semana"')
    await nav.esperar(800)
    comprobar('La hecha descartada no cuenta en «Tareas completadas esta semana»', await nav.evaluar(JS_HECHAS_SEMANA) == semana_antes - 1,
              f'{semana_antes} → {await nav.evaluar(JS_HECHAS_SEMANA)}')
    comprobar('Ni la propone el foco', await nav.evaluar(f'leerTareasYPasos().then(l => calcularFocoPropuesto(l)?.id)') not in [pendiente['id'], hecha['id']])

    # Una lectura posterior no la recrea, no la duplica ni la toca
    resumen = await leer_agenda(nav, ultima_lectura_excel)
    otra = await leer_agenda(nav, '\n'.join(l for l in ultima_lectura_excel.split('\n') if 'Test Tema 2.1 Final' not in l))
    comprobar('Lectura posterior: no la recrea ni la duplica', resumen['nuevas'] == 0 and await contar_por_titulo(nav, pendiente['titulo']) == 1
              and await contar_por_titulo(nav, hecha['titulo']) == 1, str(resumen))
    tras = await nav.evaluar(f'store.get("tasks", "{pendiente["id"]}")')
    comprobar('Lectura posterior: sigue descartada, sin «Ya no está» aunque desaparezca del Excel', tras.get('descartada') is True and 'yaNoEstaEnFuente' not in tras
              and otra['yaNoEstan'] == 0, f'{tras} · {otra}')
    await leer_agenda(nav, ultima_lectura_excel)

    # Recuperar desde Estudios › Descartadas
    await nav.evaluar('location.hash = "#estudios/tareas"')
    await nav.esperar(800)
    comprobar('Estudios: sección «Descartadas (2)» a la vista', 'Descartadas (2)' in await texto_de(nav, '#titulo-descartadas'))
    await pulsar_si_hay(nav, f'[data-accion="recuperar-tarea"][data-tarea="{pendiente["id"]}"]')
    recuperada = await nav.evaluar(f'store.get("tasks", "{pendiente["id"]}")')
    comprobar('Recuperar: vuelve a la lista y a las estadísticas', 'descartada' not in recuperada and pendiente['titulo'] in await texto_de(nav, '[data-lista=tareas-estudios]')
              and 'Descartadas (1)' in await texto_de(nav, '#titulo-descartadas'), str(recuperada))

    # «Quitar de la lista» (revisión de la versión 14): sale de «Descartadas» sin que vuelva a crearse
    id_hecha = hecha['id']
    fila_boton = lambda accion: f'[data-accion="{accion}"][data-tarea="{id_hecha}"]'
    # Desde la 7a, «Descartadas» es una tarjeta que empieza plegada: se abre para medir sus botones
    await pulsar_si_hay(nav, 'section.tarjeta-plegada[data-plegable="descartadas"] [data-accion="plegar-tarjeta"]', 300)
    boton = await evaluar_o_nada(nav, f'(b => b ? {{ texto: b.textContent.trim(), alto: b.getBoundingClientRect().height }} : null)(document.querySelector(\'[data-lista=tareas-descartadas] {fila_boton("quitar-descartada")}\'))')
    comprobar('Descartadas: cada una tiene «Quitar de la lista» (44 px), junto a «Recuperar»',
              bool(boton) and boton['texto'] == 'Quitar de la lista' and boton['alto'] >= 44, str(boton))
    await pulsar_si_hay(nav, f'[data-lista=tareas-descartadas] {fila_boton("quitar-descartada")}')
    guardada = await nav.evaluar(f'store.get("tasks", "{id_hecha}")') or {}
    ver = await evaluar_o_nada(nav, '(b => b ? { texto: b.textContent.trim(), alto: b.getBoundingClientRect().height, foco: document.activeElement === b } : null)(document.querySelector(\'[data-accion="ver-ocultas"]\'))') or {}
    comprobar('Quitar de la lista: sigue guardada y descartada (con ocultaEnDescartadas), sale de «Descartadas (0)» y aparece «Ver ocultas (1)» con el foco',
              guardada.get('descartada') is True and guardada.get('ocultaEnDescartadas') is True
              and 'Descartadas (0)' in await texto_de(nav, '#titulo-descartadas') and hecha['titulo'] not in await texto_de(nav, '[data-lista=tareas-descartadas]')
              and ver.get('texto') == 'Ver ocultas (1)' and ver.get('alto', 0) >= 44 and ver.get('foco') is True, f'{guardada} {ver}')
    comprobar('Quitar de la lista: el aviso ofrece «Deshacer»', 'Quitada de Descartadas' in await nav.texto('#notificacion-texto') and await nav.se_ve('#notificacion-accion'))
    await pulsar_si_hay(nav, '#notificacion-accion')
    comprobar('Quitar de la lista: «Deshacer» la devuelve a «Descartadas (1)»',
              'ocultaEnDescartadas' not in (await nav.evaluar(f'store.get("tasks", "{id_hecha}")') or {'ocultaEnDescartadas': 1})
              and 'Descartadas (1)' in await texto_de(nav, '#titulo-descartadas'))
    await pulsar_si_hay(nav, f'[data-lista=tareas-descartadas] {fila_boton("quitar-descartada")}')
    # Una lectura posterior no la recrea, no la duplica ni la toca
    resumen = await leer_agenda(nav, ultima_lectura_excel)
    tras = await nav.evaluar(f'store.get("tasks", "{id_hecha}")') or {}
    comprobar('Quitar de la lista: una lectura posterior no la vuelve a crear ni la duplica, y sigue oculta',
              resumen['nuevas'] == 0 and await contar_por_titulo(nav, hecha['titulo']) == 1 and tras.get('descartada') is True and tras.get('ocultaEnDescartadas') is True, str(resumen))
    # «Ver ocultas»: se ve con «Recuperar» y «Volver a Descartadas»
    await nav.evaluar('location.hash = "#estudios/tareas"')
    await nav.esperar(800)
    await pulsar_si_hay(nav, '[data-accion="ver-ocultas"]')
    ocultas = await texto_de(nav, '[data-lista=tareas-ocultas]')
    comprobar('Ver ocultas: enseña la oculta con «Recuperar» y «Volver a Descartadas»',
              hecha['titulo'] in ocultas and await nav.evaluar(f'!!document.querySelector(\'[data-lista=tareas-ocultas] {fila_boton("recuperar-tarea")}\') && !!document.querySelector(\'[data-lista=tareas-ocultas] {fila_boton("devolver-a-descartadas")}\')'), ocultas[:200])
    await pulsar_si_hay(nav, f'[data-lista=tareas-ocultas] {fila_boton("devolver-a-descartadas")}')
    comprobar('Ver ocultas: «Volver a Descartadas» la devuelve a la lista', 'Descartadas (1)' in await texto_de(nav, '#titulo-descartadas')
              and not await nav.evaluar('!!document.querySelector(\'[data-accion="ver-ocultas"]\')'))
    await pulsar_si_hay(nav, f'[data-lista=tareas-descartadas] {fila_boton("quitar-descartada")}')
    if not await nav.evaluar('!!document.querySelector("[data-lista=tareas-ocultas]")'):   # Puede seguir abierta de antes
        await pulsar_si_hay(nav, '[data-accion="ver-ocultas"]')
    await pulsar_si_hay(nav, f'[data-lista=tareas-ocultas] {fila_boton("recuperar-tarea")}')
    recuperada_oculta = await nav.evaluar(f'store.get("tasks", "{id_hecha}")') or {}
    comprobar('Ver ocultas: «Recuperar» la devuelve a las tareas, sin marcas de descartada ni de oculta',
              'descartada' not in recuperada_oculta and 'ocultaEnDescartadas' not in recuperada_oculta and recuperada_oculta.get('id') == id_hecha
              and not await nav.evaluar('!!document.querySelector(\'[data-accion="ver-ocultas"]\')'), str(recuperada_oculta))

    # Descartar desde el cajón y «Deshacer» al momento
    canvas = await nav.evaluar('store.list("tasks").then(l => l.find(t => t.origen === "canvas" && !t.hecha && t.fecha && !t.descartada))')
    hay = await pulsar_si_hay(nav, f'#lista-pendientes [data-accion="descartar-tarea"][data-tarea="{canvas["id"]}"]')
    descartada = await nav.evaluar(f'store.get("tasks", "{canvas["id"]}").then(t => t.descartada === true)')
    await pulsar_si_hay(nav, '#notificacion-accion')
    comprobar('Cajón: «Descartar» en una de Canvas y «Deshacer» la devuelve', hay and descartada
              and await nav.evaluar(f'store.get("tasks", "{canvas["id"]}")') == canvas)

    # A 390 px y con el texto al 150 %: los dos botones caben o bajan a una segunda línea, sin scroll horizontal
    await nav.evaluar('crearTarea({ titulo: "Tarea de hogar con un título bastante largo para la prueba", categoria: "hogar" })')
    await nav.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
    await poner_tamano(nav, 150)
    for ruta, lista in [('#estudios', '[data-lista=tareas-estudios]'), ('#hogar/tareas', '[data-lista=hogar]')]:
        await nav.evaluar(f'location.hash = "{ruta}"')
        await nav.esperar(800)
        await comprobar_botones_de_fila(nav, f'Móvil 150 % {ruta}', f'{lista} .acciones-fila .boton', ANCHO_MOVIL)
    await nav.evaluar('mostrarCajon(true)')
    await nav.esperar(500)
    await comprobar_botones_de_fila(nav, 'Móvil 150 %, hoja del cajón', '#lista-pendientes .acciones-fila .boton', ANCHO_MOVIL)
    await nav.evaluar('mostrarCajon(false, { moverFoco: false })')
    await nav.enviar('Emulation.clearDeviceMetricsOverride')
    await nav.evaluar('location.hash = "#hoy/ahora"; elegirAnchoCajon(ANCHO_CAJON_MINIMO)')
    await nav.esperar(800)
    dentro = await nav.evaluar('''(() => { const c = document.querySelector("#cajon").getBoundingClientRect();
        const botones = [...document.querySelectorAll("#lista-pendientes .acciones-fila .boton")];
        return botones.length > 0 && botones.every(b => { const r = b.getBoundingClientRect(); return r.right <= c.right + 0.5 && r.height >= 43.5; })
            && document.querySelector("#cajon").scrollWidth <= document.querySelector("#cajon").clientWidth; })()''')
    comprobar('PC, panel de 320 px y texto al 150 %: los botones caben en el panel, sin scroll horizontal', dentro)
    await poner_tamano(nav, 100)
    await nav.evaluar('localStorage.removeItem("panel-dispositivo:anchoCajon"); aplicarAnchoCajon(ANCHO_CAJON_NORMAL)')

    await restaurar_colecciones(nav, copia)
    await nav.evaluar('simularHoy(null); document.querySelector("#notificacion").hidden = true')
    await nav.esperar(400)


# ---------------------------------------------------------------------------
# Paso 5d: Ajustes
# ---------------------------------------------------------------------------

GRUPOS_AJUSTES = ['fuentes', 'estudios', 'proyectos', 'hogar', 'hoy']


async def poner_ajustes(nav, valores):
    """Guarda ajustes ya validados ({ id: valor }) y espera al repintado."""
    await nav.evaluar(f'guardarValoresAjustes({json.dumps(valores)})')
    await nav.esperar(500)


async def restaurar_ajustes(nav):
    await nav.evaluar('restaurarTodosLosAjustes()')
    await nav.esperar(500)


async def enviar_grupo(nav, campos):
    """Rellena el formulario del grupo abierto con { id: texto } y lo envía."""
    await nav.evaluar('(f => { for (const [id, valor] of Object.entries(' + json.dumps(campos) + ')) f.elements[id].value = valor; f.requestSubmit(); })'
                      '(document.querySelector(\'[data-formulario="ajustes-grupo"]\'))')
    await nav.esperar(500)


# ---------------------------------------------------------------------------
# Ajustes campo a campo: guardar un campo nunca cambia los demás (I-07, y la hipótesis de M-03)
# ---------------------------------------------------------------------------

JS_AJUSTES_CRUDOS = 'JSON.parse(localStorage.getItem("panel:ajustes") || "{}").general || {}'


async def probar_ajustes_campo_a_campo(nav):
    """En este navegador (localStorage): dos guardados seguidos, el formulario pintado con valores viejos, quitar un
    enlace y null como «no está» (en la lectura, en la página, en la copia y al importar una copia con null)."""
    antes = await nav.evaluar('store.get("ajustes", "general")')
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(400)
    await nav.evaluar('''guardarAjuste({ nombreExcel: "Libro inventado", nombreAlumnoExcel: "Usuario Inventado",
        enlaces: { aula: "https://ejemplo.org/aula", excel: "https://ejemplo.org/excel" } })''')

    # Dos guardados seguidos de campos distintos, sin esperar al primero
    await nav.evaluar('Promise.all([guardarAjuste({ ultimaLecturaExcel: "2026-11-04T10:00:00.000Z" }), guardarAjuste({ ultimaLecturaPracticas: "2026-11-04T10:00:01.000Z" })])')
    leidos = await nav.evaluar('leerAjustes()')
    comprobar('Ajustes: dos guardados seguidos de campos distintos no se pisan (y el nombre en el Excel sigue)',
              leidos.get('ultimaLecturaExcel') == '2026-11-04T10:00:00.000Z' and leidos.get('ultimaLecturaPracticas') == '2026-11-04T10:00:01.000Z'
              and leidos.get('nombreAlumnoExcel') == 'Usuario Inventado', json.dumps(leidos, ensure_ascii=False))

    # El formulario se pintó con valores viejos: mientras, el nombre cambió (otro dispositivo, otra pestaña)
    await nav.evaluar('location.hash = "#ajustes/fuentes"')
    await nav.esperar(700)
    await nav.evaluar(f'''(() => {{ const todo = JSON.parse(localStorage.getItem("panel:ajustes"));
        todo.general.nombreAlumnoExcel = "Nombre Nuevo Inventado"; todo.general.ultimaCopia = "2026-11-03";
        localStorage.setItem("panel:ajustes", JSON.stringify(todo)); }})()''')
    await nav.evaluar('document.querySelector("#enlace-repositorio").value = "https://ejemplo.org/repositorio"; document.querySelector("#form-enlaces").requestSubmit()')
    await nav.esperar(600)
    leidos = await nav.evaluar('leerAjustes()')
    comprobar('Ajustes: guardar un enlace con el formulario pintado con valores viejos no pisa lo que no tocaste',
              leidos.get('nombreAlumnoExcel') == 'Nombre Nuevo Inventado' and leidos.get('ultimaCopia') == '2026-11-03'
              and leidos.get('enlaces', {}).get('repositorio') == 'https://ejemplo.org/repositorio'
              and leidos.get('enlaces', {}).get('aula') == 'https://ejemplo.org/aula', json.dumps(leidos, ensure_ascii=False))

    # Quitar un enlace (campo vacío): desaparece, aunque por dentro quede como null
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(400)
    await nav.evaluar('location.hash = "#ajustes/fuentes"')
    await nav.esperar(700)
    await nav.evaluar('document.querySelector("#enlace-aula").value = ""; document.querySelector("#form-enlaces").requestSubmit()')
    await nav.esperar(600)
    enlaces = await nav.evaluar('leerAjustes().then(a => a.enlaces)')
    cabecera = await nav.evaluar('[...document.querySelectorAll("#form-enlaces a.boton")].map(a => a.href)')
    comprobar('Ajustes: quitar un enlace lo quita (en los ajustes y en la cabecera) y deja los demás',
              'aula' not in enlaces and enlaces.get('excel') == 'https://ejemplo.org/excel' and 'https://ejemplo.org/aula' not in cabecera
              and 'https://ejemplo.org/excel' in cabecera, f'{enlaces} {cabecera}')

    # null = «no está», en todas partes
    await nav.evaluar('guardarAjuste({ nombreExcel: null, ultimaLecturaPracticas: undefined })')
    await nav.esperar(500)
    leidos = await nav.evaluar('leerAjustes()')
    crudos = await nav.evaluar(JS_AJUSTES_CRUDOS)
    comprobar('Ajustes: un campo a null no aparece al leer los ajustes (por dentro puede estar como null)',
              'nombreExcel' not in leidos and 'ultimaLecturaPracticas' not in leidos and leidos.get('nombreAlumnoExcel') == 'Nombre Nuevo Inventado',
              f'{sorted(leidos)} · crudos: {sorted(crudos)}')
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(300)
    await nav.evaluar('location.hash = "#ajustes/fuentes"')
    await nav.esperar(700)
    comprobar('Ajustes: con el nombre del fichero a null, el campo sale vacío y las prácticas no se leen',
              await nav.evaluar('document.querySelector("#nombre-excel").value') == ''
              and await nav.evaluar('leerAjustes().then(a => !String(a.nombreExcel || "").trim())'))
    copia = await nav.evaluar('leerTodasLasColecciones().then(c => JSON.stringify(c.ajustes))')
    comprobar('Ajustes: la copia de seguridad no lleva campos a null', 'null' not in copia, copia[:200])

    # Una copia (o el documento de otro dispositivo) con null dentro: se lee como «no está»
    await nav.evaluar('''store.set("ajustes", "general", { id: "general", nombreExcel: null, nombreAlumnoExcel: "Usuario Inventado",
        enlaces: { aula: null, excel: "https://ejemplo.org/excel" }, valores: { diasAvisoCopia: null }, ultimaCopia: null })''')
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(600)
    leidos = await nav.evaluar('leerAjustes()')
    comprobar('Ajustes: un documento importado con null se lee sin ellos (enlaces, valores y fechas)',
              leidos.get('enlaces') == {'excel': 'https://ejemplo.org/excel'} and leidos.get('valores') == {}
              and 'ultimaCopia' not in leidos and 'nombreExcel' not in leidos, json.dumps(leidos))
    comprobar('Ajustes: con «Última copia» a null, la cabecera dice «nunca» y el valor por defecto se usa',
              'nunca' in await texto_de(nav, '#texto-copia') and await nav.evaluar('valorAjuste("diasAvisoCopia")') == await nav.evaluar('definicionAjuste("diasAvisoCopia").porDefecto'),
              await texto_de(nav, '#texto-copia'))

    await nav.evaluar(f'store.set("ajustes", "general", {json.dumps(antes or {"id": "general"})}).then(() => leerAjustes())')
    await nav.esperar(500)


# Base de datos de claude.ai simulada para probar el orden de las escrituras: cada escritura puede tardar en
# confirmarse (window.__retrasosConfirmacion, en ms, uno por escritura) y su «eco» (la instantánea que la devuelve)
# puede llegar tarde (window.__retrasosEco). El eco lleva el documento tal como quedó en ESA escritura: si llega
# después de otra escritura, es un eco viejo. Las instantáneas llegan en el orden en que se programan.
JS_BASE_CON_RETRASOS = r'''
(() => {
  const estado = {};
  const oyentes = [];
  window.__llamadas = [];
  window.__retrasosConfirmacion = [];
  window.__retrasosEco = [];
  const esperar = (ms) => new Promise((r) => setTimeout(r, ms));
  const copia = (d) => JSON.parse(JSON.stringify(d));
  const esObjeto = (v) => v && typeof v === 'object' && !Array.isArray(v);
  const mezclar = (a, b) => { const r = { ...a }; for (const [k, v] of Object.entries(b)) r[k] = esObjeto(v) && esObjeto(r[k]) ? mezclar(r[k], v) : v; return r; };
  const foto = (id, datos) => ({ id, exists: true, data: () => copia(datos), metadata: { fromCache: false, hasPendingWrites: false } });
  let ultimoEco = 0;   // Como en la base real, las instantáneas llegan en orden: un eco nunca adelanta al anterior
  function eco(col, tipo, id, datos) {
    ultimoEco = Math.max(ultimoEco + 1, performance.now() + (window.__retrasosEco.shift() || 0));
    const cambio = { type: tipo, doc: foto(id, datos) };
    setTimeout(() => oyentes.filter((o) => o.col === col).forEach((o) =>
      o.next({ docs: [], size: 0, empty: true, metadata: { fromCache: false, hasPendingWrites: false }, docChanges: () => [cambio] })),
      ultimoEco - performance.now());
  }
  async function escribir(tipo, col, id, cambiar) {
    window.__llamadas.push({ tipo, col, id, inicio: performance.now() });
    const clave = col + '/' + id;
    const existia = clave in estado;
    cambiar(clave);
    const ahora = estado[clave];
    eco(col, tipo === 'delete' ? 'removed' : (existia ? 'modified' : 'added'), id, ahora ?? {});
    await esperar(window.__retrasosConfirmacion.shift() || 0);
  }
  const db = {
    collection(col) {
      return {
        onSnapshot(next) {
          oyentes.push({ col, next });
          const docs = Object.entries(estado).filter(([p]) => p.startsWith(col + '/')).map(([p, d]) => foto(p.split('/')[1], d));
          setTimeout(() => next({ docs, size: docs.length, empty: !docs.length, metadata: { fromCache: false, hasPendingWrites: false },
            docChanges: () => docs.map((doc) => ({ type: 'added', doc })) }), 5);
          return () => {};
        },
        doc(id) {
          return {
            set: (datos) => escribir('set', col, id, (clave) => { estado[clave] = copia(datos); }),
            update: (datos) => {
              if (!((col + '/' + id) in estado)) { const e = new Error('no existe'); e.code = 'invalid_argument'; return Promise.reject(e); }
              return escribir('update', col, id, (clave) => { estado[clave] = mezclar(estado[clave], copia(datos)); });
            },
            get: async () => {
              const datos = estado[col + '/' + id];
              return { id, exists: datos !== undefined, data: () => (datos === undefined ? undefined : copia(datos)),
                       metadata: { fromCache: false, hasPendingWrites: false } };
            },
            delete: () => escribir('delete', col, id, (clave) => { delete estado[clave]; })
          };
        }
      };
    }
  };
  window.__estadoBase = estado;
  window.claude = { use: async (nombre) => (nombre === 'db' ? db : null) };
})();
'''


async def probar_ajustes_en_claude_con_retrasos(nav, url=URL_PANEL):
    """En claude.ai (base simulada con retrasos): las escrituras de un documento van en cola y un eco viejo no borra
    un campo más nuevo de la copia, así que un guardado posterior no lo pierde."""
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        pestana, conexion, contexto = await abrir_pestana_aislada(navegador_cdp, url + '#hoy', [JS_BASE_CON_RETRASOS])
        try:
            await esperar_panel_listo(pestana, url)
            await pestana.esperar(1500)   # Lo que escribe el panel al arrancar ya está confirmado
            await pestana.evaluar('guardarAjuste({ nombreAlumnoExcel: "Usuario Inventado" })')
            await pestana.esperar(300)
            base = 'window.__estadoBase["ajustes/general"] || {}'

            # 1) Dos guardados seguidos; el primero tarda en confirmarse: el segundo espera y no se pierde ninguno
            await pestana.evaluar('window.__llamadas = []; window.__retrasosConfirmacion = [400, 0]')
            await pestana.evaluar('Promise.all([guardarAjuste({ nombreExcel: "Libro inventado" }), guardarAjuste({ ultimaLecturaExcel: "2026-11-04T10:00:00.000Z" })])')
            llamadas = [l for l in await pestana.evaluar('window.__llamadas') if l['col'] == 'ajustes']
            en_base = await pestana.evaluar(base)
            leidos = await pestana.evaluar('leerAjustes()')
            comprobar('claude.ai · dos guardados seguidos: el segundo espera a que la base confirme el primero',
                      len(llamadas) == 2 and llamadas[1]['inicio'] - llamadas[0]['inicio'] >= 390, json.dumps(llamadas))
            comprobar('claude.ai · dos guardados seguidos con el primero retrasado: no se pierde ninguno (en la base y en la copia)',
                      all(d.get('nombreExcel') == 'Libro inventado' and d.get('ultimaLecturaExcel') == '2026-11-04T10:00:00.000Z'
                          and d.get('nombreAlumnoExcel') == 'Usuario Inventado' for d in (en_base, leidos)), json.dumps([en_base, leidos], ensure_ascii=False))

            # 2) Un eco viejo llega después de un guardado más nuevo; justo entonces se guarda otro campo
            await pestana.evaluar('window.__retrasosEco = [400, 1000]')
            await pestana.evaluar('guardarAjuste({ ultimaLecturaPracticas: "2026-11-04T11:00:00.000Z" }).then(() => guardarAjuste({ ultimaCopia: "2026-11-04" }))')
            await pestana.esperar(600)   # Ya ha llegado el eco del primero (sin ultimaCopia); el del segundo, todavía no
            # Y el siguiente guardado llega antes que ese eco (en orden: su eco tampoco lo adelanta)
            en_copia = await pestana.evaluar('leerAjustes()')
            comprobar('claude.ai · un eco viejo no quita de la copia un campo guardado después',
                      en_copia.get('ultimaCopia') == '2026-11-04' and en_copia.get('ultimaLecturaPracticas') == '2026-11-04T11:00:00.000Z',
                      json.dumps(en_copia))
            await pestana.evaluar('guardarAjuste({ ultimaSyncCanvas: "2026-11-04T12:00:00.000Z" })')
            await pestana.esperar(1500)  # Llegan todos los ecos
            en_base = await pestana.evaluar(base)
            leidos = await pestana.evaluar('leerAjustes()')
            comprobar('claude.ai · tras el eco viejo, guardar otro campo no pierde ninguno (en la base y en la copia)',
                      all(d.get('ultimaCopia') == '2026-11-04' and d.get('ultimaLecturaPracticas') == '2026-11-04T11:00:00.000Z'
                          and d.get('ultimaSyncCanvas') == '2026-11-04T12:00:00.000Z' and d.get('nombreAlumnoExcel') == 'Usuario Inventado'
                          and d.get('nombreExcel') == 'Libro inventado' for d in (en_base, leidos)), json.dumps([en_base, leidos], ensure_ascii=False))
            await pestana.evaluar('0')
            comprobar('claude.ai · escrituras con retrasos: sin errores de JavaScript', not pestana.errores_js, str(pestana.errores_js))
        finally:
            await conexion.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


# Copia inventada para importar: ajustes con ultimaCopia y unas tareas, para que importar tarde un rato
COPIA_PARA_IMPORTAR_I09 = {
    'app': 'panel-tareas', 'version': None, 'creada': '2026-11-01T09:00:00.000Z',
    'colecciones': {
        'ajustes': [{'id': 'general', 'ultimaCopia': '2026-11-01', 'nombreExcel': 'Libro inventado'}],
        'tasks': [{'id': f'importada-{numero}', 'titulo': f'Tarea inventada {numero}', 'categoria': 'Hogar', 'origen': 'mia',
                   'estado': 'pendiente', 'creada': '2026-11-01T09:00:00.000Z'} for numero in range(12)]}}


async def probar_importar_con_otro_dispositivo_guardando(nav, url=URL_PANEL):
    """I-09: el dispositivo A importa una copia mientras el B guarda ajustes varias veces (con latencia y eventos que
    llegan tarde). Al final ultimaCopia sigue en la base y en los dos, y no quedan escrituras en bucle."""
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        pestana_a, conexion_a, contexto = await abrir_pestana_aislada(navegador_cdp, url + '#hoy', [JS_BASE_DOS_DISPOSITIVOS])
        conexion_b = None
        try:
            await esperar_panel_listo(pestana_a, url)
            pestana_b, conexion_b = await abrir_otra_pestana(navegador_cdp, contexto, url + '#hoy', [JS_BASE_DOS_DISPOSITIVOS])
            await esperar_panel_listo(pestana_b, url)
            await pestana_a.esperar(1500)   # Lo que escriben los dos al arrancar ya ha llegado a ambos
            await pestana_b.evaluar('guardarAjuste({ mesesConFijosCopiados: ["2026-10"] })')
            await pestana_a.esperar(500)

            copia = dict(COPIA_PARA_IMPORTAR_I09, version=await pestana_a.evaluar('VERSION_COPIA'))
            # A importa (lo mismo que hace importarCopia tras confirmar); B, mientras tanto, guarda un ajuste tras otro.
            # Y B guarda también en cuanto le llega de fuera el documento de ajustes sin versionDatos (o sin él): así cae
            # seguro en el rato en que (con el fallo) A lo había borrado y aún no lo había vuelto a escribir.
            await pestana_b.evaluar('''window.__guardadosB = 0; window.__erroresB = []; window.__pararB = false;
                window.__guardarB = () => { window.__guardadosB++;
                  return guardarAjuste({ ultimaSyncCanvas: new Date(Date.parse("2026-11-04T12:00:00.000Z") + window.__guardadosB).toISOString() })
                    .catch((error) => window.__erroresB.push(String(error))); };
                window.__sinAjustesB = 0;
                store.onChange((cambio) => cambio.tipo === "externo" && store.get("ajustes", "general").then((documento) => {
                  if ((!documento || documento.versionDatos === undefined) && !window.__pararB) { window.__sinAjustesB++; window.__guardarB(); } }));
                window.__bucleB = (async () => { while (!window.__pararB) {
                  await window.__guardarB(); await new Promise((r) => setTimeout(r, 20)); } })(); 0''')
            await pestana_a.evaluar(f'''(async () => {{ const datos = {json.dumps(copia, ensure_ascii=False)};
                await sustituirDatos(convertirColeccionesAVersionActual(datos.colecciones, datos.version));
                await guardarAjuste({{ versionDatos: VERSION_COPIA }}); }})()''')
            await pestana_b.esperar(600)
            await pestana_b.evaluar('window.__pararB = true; window.__bucleB')
            await pestana_a.esperar(2500)   # Llegan todos los cambios a los dos

            en_base = await pestana_a.evaluar('window.__leerBase().then((estado) => estado["ajustes/general"] || {})')
            en_a = await pestana_a.evaluar('leerAjustes()')
            en_b = await pestana_b.evaluar('leerAjustes()')
            guardados_b = await pestana_b.evaluar('window.__guardadosB')
            comprobar('I-09 · B ha guardado ajustes varias veces mientras A importaba', guardados_b >= 5, str(guardados_b))
            comprobar('I-09 · importar con el otro dispositivo guardando: ultimaCopia sigue en la base, en A y en B',
                      all(d.get('ultimaCopia') == '2026-11-01' and d.get('nombreExcel') == 'Libro inventado' for d in (en_base, en_a, en_b)),
                      json.dumps([en_base, en_a, en_b], ensure_ascii=False))
            comprobar('I-09 · y lo último que guardó B también está (en la base y en los dos)',
                      all(d.get('ultimaSyncCanvas') and d.get('ultimaSyncCanvas') == en_base.get('ultimaSyncCanvas') for d in (en_a, en_b)),
                      json.dumps([en_base.get('ultimaSyncCanvas'), en_a.get('ultimaSyncCanvas'), en_b.get('ultimaSyncCanvas')]))
            tareas_a = await pestana_a.evaluar('store.list("tasks").then((l) => l.map((t) => t.id).sort())')
            tareas_b = await pestana_b.evaluar('store.list("tasks").then((l) => l.map((t) => t.id).sort())')
            esperadas = sorted(t['id'] for t in COPIA_PARA_IMPORTAR_I09['colecciones']['tasks'])
            comprobar('I-09 · los dos ven exactamente las tareas de la copia', tareas_a == esperadas and tareas_b == esperadas,
                      f'{tareas_a} {tareas_b}')
            # Sin escrituras en bucle: con todo quieto, en 2 s ninguno de los dos escribe nada
            antes = [len(await p.evaluar('window.__llamadas')) for p in (pestana_a, pestana_b)]
            await pestana_a.esperar(2000)
            despues = [len(await p.evaluar('window.__llamadas')) for p in (pestana_a, pestana_b)]
            comprobar('I-09 · después, ninguno de los dos sigue escribiendo (sin bucle)', antes == despues, f'{antes} → {despues}')
            errores_b = await pestana_b.evaluar('window.__erroresB')
            comprobar('I-09 · sin errores al guardar ni de JavaScript en los dos',
                      not errores_b and not pestana_a.errores_js and not pestana_b.errores_js,
                      f'{errores_b} {pestana_a.errores_js} {pestana_b.errores_js}')
        finally:
            await conexion_a.close()
            if conexion_b:
                await conexion_b.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


# ---------------------------------------------------------------------------
# Tarjetas plegables (37-tarjetas-plegables.js)
# ---------------------------------------------------------------------------

CLAVE_PLEGADOS = 'panel-dispositivo:plegados'


async def preparar_estudios_con_plegables(nav, dia):
    """Deja en Estudios una práctica por apuntar y un cambio sin ver (para «Pendientes de apuntar» y «Cambios»)."""
    await nav.evaluar(f'''store.set("tasks", "practica-plegable", {{ id: "practica-plegable", titulo: "Práctica 07_01_01",
        categoria: "estudios", origen: "excel", hojaOrigen: "practicas", asignatura: "matematicas", codigoPractica: "07_01_01",
        claveFuente: "matematicas::07_01_01", fecha: "{dia_mas(dia, 7)}", hecha: false, pendienteEnAgenda: true,
        pendienteDeApuntar: false, tipo: "entrega", evaluable: true, creada: "{dia}",
        estadoEnExcel: {{ hecha: false, texto: "No he empezado", corregida: false }}, corregida: false }})''')
    await nav.evaluar('store.set("cambiosFuentes", "c-plegable", { id: "c-plegable", fuente: "excel", tipo: "nueva", tareaId: "practica-plegable", '
                      'titulo: "Cambio inventado", detalle: { despues: null }, fecha: obtenerHoy(), visto: false })')


# Tarjetas plegables de Estudios y subpestaña donde vive cada una
SUBPESTANA_DE_TARJETA_ESTUDIOS = {'pendientes-apuntar': 'semana', 'cambios-fuentes': 'fuentes', 'tareas-estudios': 'tareas'}


async def ir_a_tarjeta(nav, clave):
    await abrir_subpestana_estudios(nav, SUBPESTANA_DE_TARJETA_ESTUDIOS[clave], 300)


async def estado_tarjeta_estudios(nav, clave):
    await ir_a_tarjeta(nav, clave)
    return await estado_tarjeta(nav, clave)


async def probar_tarjetas_plegables(nav, ultima_lectura_excel):
    dia = DIA_AGENDA_EJEMPLO
    await nav.evaluar(f'simularHoy("{dia}"); estadoEstudios.asignatura = null')
    copia = await guardar_colecciones(nav)
    await nav.evaluar(f'localStorage.removeItem("{CLAVE_PLEGADOS}")')
    await preparar_estudios_con_plegables(nav, dia)
    await nav.evaluar('location.hash = "#estudios"; location.reload()')
    await nav.esperar(1800)
    await nav.evaluar(f'simularHoy("{dia}")')
    await nav.esperar(500)

    # 1) Por defecto: «Pendientes de apuntar» y «Cambios» plegadas, con título, contador y (Pendientes) el aviso corto
    pendientes = await estado_tarjeta_estudios(nav, 'pendientes-apuntar')
    cambios = await estado_tarjeta_estudios(nav, 'cambios-fuentes')
    tareas = await estado_tarjeta_estudios(nav, 'tareas-estudios')
    comprobar('Plegables: la flecha es un button con aria-expanded y aria-controls hacia el cuerpo de su tarjeta',
              all(t.get('esBoton') and t.get('cuerpoEnLaTarjeta') for t in (pendientes, cambios, tareas)), json.dumps([pendientes, cambios, tareas], ensure_ascii=False)[:400])
    comprobar('Plegables: «Pendientes de apuntar» y «Cambios desde la última lectura» empiezan plegadas; «Tareas», abierta',
              pendientes.get('expandida') == 'false' and pendientes.get('cuerpoSeVe') is False
              and cambios.get('expandida') == 'false' and cambios.get('cuerpoSeVe') is False
              and tareas.get('expandida') == 'true' and tareas.get('cuerpoSeVe') is True,
              f'{pendientes.get("expandida")} {cambios.get("expandida")} {tareas.get("expandida")}')
    comprobar('Plegables: plegada se ve el título y el contador («Pendientes de apuntar… 1», «Cambios… N») y no el contenido',
              pendientes.get('visible', '').startswith('Pendientes de apuntar o actualizar en el Excel 1')
              and 'Hoja Agenda' not in pendientes.get('visible', '') and 'Copiar todas' not in pendientes.get('visible', '')
              and re.match(r'^Cambios desde la última lectura \d+$', cambios.get('visible', '')),
              f'{pendientes.get("visible")} | {cambios.get("visible")}')
    await ir_a_tarjeta(nav, "pendientes-apuntar")
    aviso = await evaluar_o_nada(nav, f'''(a => a && a.getClientRects().length > 0 ? {{ texto: a.innerText.trim(), icono: !!a.querySelector("svg"),
        color: getComputedStyle(a).color, naranja: (e => (e.style.color = "var(--naranja-texto)", getComputedStyle(e).color))(document.body.appendChild(document.createElement("i"))) }} : null)
        ({js_tarjeta("pendientes-apuntar")}.querySelector(".tarjeta-cabecera .aviso-plegada"))''')
    comprobar('Plegables: «Pendientes de apuntar» plegada sigue avisando en su cabecera: icono y frase corta, en naranja',
              bool(aviso) and aviso['icono'] and aviso['texto'] == 'Falta pasarlo al Excel' and aviso['color'] == aviso['naranja'], str(aviso))

    # 2) La flecha: gris (ni naranja, ni azul, ni verde, ni rojo), 44 px, arriba a la derecha
    await ir_a_tarjeta(nav, "pendientes-apuntar")
    flecha = await evaluar_o_nada(nav, f'''(b => {{
        if (!b) return null;
        const color = (valor) => (e => (e.style.color = valor, getComputedStyle(e).color))(document.body.appendChild(document.createElement("i")));
        const c = getComputedStyle(b), r = b.getBoundingClientRect(), t = b.closest("section").getBoundingClientRect();
        return {{ color: c.color, borde: c.borderTopColor, fondo: c.backgroundColor, apagado: color("var(--apagado)"),
                 acentos: ["--naranja", "--naranja-texto", "--naranja-borde", "--azul", "--azul-texto", "--azul-borde", "--verde", "--verde-texto", "--verde-borde"].map(v => color("var(" + v + ")")),
                 ancho: r.width, alto: r.height, arribaDerecha: t.right - r.right < 40 && r.top - t.top < 40 }};
    }})({js_tarjeta("pendientes-apuntar")}.querySelector(".boton-plegar"))''')
    def sin_acento(f):
        rojo = lambda c: (lambda n: len(n) >= 3 and n[0] > 150 and n[1] < 100 and n[2] < 100)([int(x) for x in re.findall(r'\d+', c)[:3]])
        return all(c not in f['acentos'] and not rojo(c) for c in (f['color'], f['borde'], f['fondo']) if c != 'rgba(0, 0, 0, 0)')
    comprobar('Plegables: la flecha es gris (sin naranja, azul, verde ni rojo), de 44 × 44 px como mínimo y arriba a la derecha',
              bool(flecha) and flecha['color'] == flecha['apagado'] and sin_acento(flecha) and flecha['ancho'] >= 44 and flecha['alto'] >= 44 and flecha['arribaDerecha'], str(flecha))

    # 3) Se despliega y se pliega con la flecha
    await ir_a_tarjeta(nav, "pendientes-apuntar")
    await nav.evaluar(f'{js_tarjeta("pendientes-apuntar")}?.querySelector(".boton-plegar")?.click()')
    await nav.esperar(300)
    abierta = await estado_tarjeta_estudios(nav, 'pendientes-apuntar')
    comprobar('Plegables: al pulsar la flecha se despliega (aria-expanded="true", se ve el contenido y ya no el aviso corto)',
              abierta.get('expandida') == 'true' and abierta.get('cuerpoSeVe') is True and 'Hoja Agenda' in abierta.get('visible', '')
              and 'Falta pasarlo al Excel' not in abierta.get('cabecera', ''), str(abierta)[:300])
    await ir_a_tarjeta(nav, "tareas-estudios")
    await nav.evaluar(f'{js_tarjeta("tareas-estudios")}?.querySelector(".boton-plegar")?.click()')
    await nav.esperar(300)
    tareas = await estado_tarjeta_estudios(nav, 'tareas-estudios')
    comprobar('Plegables: y se pliega («Tareas» plegada: se ve su título y su contador, no la lista)',
              tareas.get('expandida') == 'false' and tareas.get('cuerpoSeVe') is False and re.match(r'^Tareas \d+$', tareas.get('visible', '')), tareas.get('visible'))

    # 4) Con el teclado: Intro y Espacio la accionan
    await ir_a_tarjeta(nav, "cambios-fuentes")
    await evaluar_o_nada(nav, f'{js_tarjeta("cambios-fuentes")}.querySelector(".boton-plegar").focus()')
    await pulsar_tecla_que_acciona(nav, 'Enter')
    con_intro = (await estado_tarjeta_estudios(nav, 'cambios-fuentes')).get('expandida')
    await pulsar_tecla_que_acciona(nav, ' ')
    con_espacio = (await estado_tarjeta_estudios(nav, 'cambios-fuentes')).get('expandida')
    comprobar('Plegables: con el foco en la flecha, Intro la despliega y Espacio la vuelve a plegar', con_intro == 'true' and con_espacio == 'false', f'{con_intro} {con_espacio}')
    await pulsar_tecla_que_acciona(nav, 'Enter')   # «Cambios» queda abierta para lo siguiente

    # 5) Repintar por un cambio de datos no pierde el estado ni el foco (I-02)
    await ir_a_tarjeta(nav, "pendientes-apuntar")
    await evaluar_o_nada(nav, f'{js_tarjeta("pendientes-apuntar")}.querySelector(".boton-plegar").focus()')
    await nav.evaluar('crearTarea({ titulo: "Tarea inventada para repintar", categoria: "hogar" })')
    await nav.esperar(800)
    foco = await nav.evaluar('document.activeElement && document.activeElement.dataset.claveFoco || ""')
    tras = [await estado_tarjeta_estudios(nav, clave) for clave in ('pendientes-apuntar', 'cambios-fuentes', 'tareas-estudios')]
    comprobar('Plegables: tras repintar por un cambio de datos siguen igual (abierta, abierta, plegada) y el foco sigue en la flecha',
              [t.get('expandida') for t in tras] == ['true', 'true', 'false'] and foco == 'plegar-pendientes-apuntar', f'{[t.get("expandida") for t in tras]} {foco}')

    # 6) Se recuerda al recargar, en este dispositivo (localStorage) y no en la base compartida
    await nav.evaluar('location.reload()')
    await nav.esperar(1800)
    await nav.evaluar(f'simularHoy("{dia}")')
    await nav.esperar(500)
    recargada = [(await estado_tarjeta_estudios(nav, clave)).get('expandida') for clave in ('pendientes-apuntar', 'cambios-fuentes', 'tareas-estudios')]
    guardado = await nav.evaluar(f'localStorage.getItem("{CLAVE_PLEGADOS}")')
    en_la_base = await nav.evaluar('leerAjustes().then(a => JSON.stringify(a).includes("plegad"))')
    comprobar('Plegables: al recargar se recuerda (abierta, abierta, plegada), en el localStorage de este dispositivo y no en los datos',
              recargada == ['true', 'true', 'false'] and guardado and json.loads(guardado).get('tareas-estudios') is True and not en_la_base,
              f'{recargada} {guardado} {en_la_base}')

    # 7) Si el foco va a algo de dentro de una tarjeta plegada, se abre sola, sin guardarlo
    await ir_a_tarjeta(nav, "pendientes-apuntar")
    await nav.evaluar(f'{js_tarjeta("pendientes-apuntar")}?.querySelector(".boton-plegar")?.click()')
    await nav.esperar(300)
    await evaluar_o_nada(nav, 'irA(\'[data-clave-foco="copiar-todas"]\')')
    await nav.esperar(300)
    abierta_sola = await estado_tarjeta_estudios(nav, 'pendientes-apuntar')
    foco = await nav.evaluar('document.activeElement && document.activeElement.dataset.claveFoco || ""')
    guardado = json.loads(await nav.evaluar(f'localStorage.getItem("{CLAVE_PLEGADOS}")') or '{}')
    comprobar('Plegables: ir a un botón de dentro de una tarjeta plegada («Copiar todas las filas») la abre, sin guardarlo como preferencia',
              abierta_sola.get('expandida') == 'true' and abierta_sola.get('cuerpoSeVe') is True and foco == 'copiar-todas'
              and guardado.get('pendientes-apuntar') is True, f'{abierta_sola.get("expandida")} {foco} {guardado}')
    await nav.evaluar('location.reload()')
    await nav.esperar(1800)
    comprobar('Plegables: y al recargar vuelve a salir plegada', (await estado_tarjeta_estudios(nav, 'pendientes-apuntar')).get('expandida') == 'false')

    # 8) Móvil de 390 px con el texto al 150 %: la flecha cabe, mide 44 px y se ven título y contador
    await nav.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
    await nav.evaluar('aplicarTamanoTexto(150)')
    await nav.esperar(600)
    await ir_a_tarjeta(nav, "pendientes-apuntar")
    movil = await evaluar_o_nada(nav, f'''(t => {{
        const b = t.querySelector(".boton-plegar"), r = b.getBoundingClientRect(), h = t.querySelector("h2").getBoundingClientRect();
        const contador = t.querySelector(".contador-texto").getBoundingClientRect();
        return {{ ancho: r.width, alto: r.height, derecha: r.right, dentro: r.right <= t.getBoundingClientRect().right,
                 sinScroll: document.documentElement.scrollWidth <= {ANCHO_MOVIL}, titulo: h.width > 0, contador: contador.width > 0 && contador.right <= {ANCHO_MOVIL} }};
    }})({js_tarjeta("pendientes-apuntar")})''')
    await ir_a_tarjeta(nav, "pendientes-apuntar")
    await nav.evaluar(f'{js_tarjeta("pendientes-apuntar")}?.querySelector(".boton-plegar")?.click()')
    await nav.esperar(300)
    abierta_movil = (await estado_tarjeta_estudios(nav, 'pendientes-apuntar')).get('cuerpoSeVe')
    await ir_a_tarjeta(nav, "pendientes-apuntar")
    await nav.evaluar(f'{js_tarjeta("pendientes-apuntar")}?.querySelector(".boton-plegar")?.click()')
    await nav.evaluar('aplicarTamanoTexto(100)')
    await nav.enviar('Emulation.clearDeviceMetricsOverride')
    await nav.esperar(500)
    comprobar('Plegables: en móvil de 390 px con el texto al 150 %, la flecha mide 44 px y cabe, sin scroll horizontal; se ven título y contador, y despliega',
              bool(movil) and movil['ancho'] >= 44 and movil['alto'] >= 44 and movil['dentro'] and movil['sinScroll'] and movil['titulo'] and movil['contador']
              and abierta_movil is True, f'{movil} {abierta_movil}')

    # 9) prefers-reduced-motion: la flecha gira sin animación
    duracion = lambda: evaluar_o_nada(nav, f'(i => i ? getComputedStyle(i).transitionDuration : null)({js_tarjeta("pendientes-apuntar")}.querySelector(".icono-plegar"))')
    await ir_a_tarjeta(nav, "pendientes-apuntar")
    normal = await duracion()
    await nav.enviar('Emulation.setEmulatedMedia', features=[{'name': 'prefers-reduced-motion', 'value': 'reduce'}])
    reducido = await duracion()
    await nav.enviar('Emulation.setEmulatedMedia', features=[])
    comprobar('Plegables: con prefers-reduced-motion la flecha cambia sin animación', normal not in (None, '0s') and reducido == '0s', f'{normal} {reducido}')

    await nav.evaluar(f'localStorage.removeItem("{CLAVE_PLEGADOS}"); estadoEstudios.filtroTareas = FILTRO_ESTUDIOS_INICIAL; location.hash = "#hoy"')
    await nav.esperar(500)
    await restaurar_colecciones(nav, copia)
    await nav.evaluar('store.list("tasks").then(l => Promise.all(l.filter(t => t.titulo === "Tarea inventada para repintar").map(t => store.remove("tasks", t.id))))')
    await nav.evaluar('simularHoy(null)')
    await nav.esperar(400)

# Resto de tarjetas plegables: dónde está cada una (dirección) y su clave. Todas empiezan abiertas.
TARJETAS_PLEGABLES_ABIERTAS = [
    ('#estudios/fuentes', 'estado-fuentes'), ('#estudios/asignaturas', 'asignaturas-estudios'), ('#estudios/asignaturas', 'registro-notas'),
    ('#estudios/progreso', 'entregas-semana'), ('#hogar/balance', 'movimientos-mes'), ('#hogar/platos', 'mis-platos'), ('#hogar/menu', 'menu-semana'),
    ('#proyectos/revista', 'hoja-ruta'), ('#proyectos/revista', 'diario-proyecto'),
    ('#ajustes/estudios', 'reglas-tipo'), ('#ajustes/estudios', 'asignaturas-ajustes')]


async def probar_mas_tarjetas_plegables(nav, ultima_lectura_excel):
    await nav.evaluar(f'localStorage.removeItem("{CLAVE_PLEGADOS}"); location.reload()')
    await nav.esperar(1800)
    # 1) Las demás tarjetas que abultan se pliegan y empiezan abiertas; las de Hoy, no
    estados = {}
    for direccion, clave in TARJETAS_PLEGABLES_ABIERTAS:
        await nav.evaluar(f'location.hash = "{direccion}"')
        await nav.esperar(500)
        estados[clave] = await estado_tarjeta(nav, clave)
    mal = {clave: e.get('expandida') for clave, e in estados.items() if not (e.get('esBoton') and e.get('expandida') == 'true' and e.get('cuerpoSeVe'))}
    comprobar('Plegables: Estado de las fuentes, Asignaturas, Registro de notas, Entregas por semana, Movimientos, Mis platos, Menú, '
              'Hoja de ruta, Diario, Reglas de tipo y Asignaturas (Ajustes) llevan flecha y empiezan abiertas', not mal, json.dumps(mal))
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(500)
    comprobar('Plegables: las tarjetas de Hoy no se pliegan', await nav.evaluar('document.querySelectorAll("#contenido .boton-plegar").length') == 0)

    # 2) «Estado de las fuentes» plegada con la última lectura de prácticas fallida: el aviso corto sigue en la cabecera
    alumno_antes = await nav.evaluar('leerAjustes().then(a => a.nombreAlumnoExcel ?? null)')
    await nav.evaluar('guardarAjuste({ nombreAlumnoExcel: "Usuario Inventado", avisoPracticas: "No encuentro tu nombre en la hoja de Matemáticas." })')
    await nav.evaluar('location.hash = "#estudios/fuentes"')
    await nav.esperar(700)
    await nav.evaluar(f'{js_tarjeta("estado-fuentes")}?.querySelector(".boton-plegar")?.click()')
    await nav.esperar(300)
    fuentes = await estado_tarjeta(nav, 'estado-fuentes')
    aviso = await evaluar_o_nada(nav, f'''(a => a && a.getClientRects().length > 0 ? {{ texto: a.innerText.trim(), icono: !!a.querySelector("svg"),
        naranja: getComputedStyle(a).color === (e => (e.style.color = "var(--naranja-texto)", getComputedStyle(e).color))(document.body.appendChild(document.createElement("i"))),
        flechaGris: getComputedStyle(a.closest("section").querySelector(".boton-plegar")).color === (e => (e.style.color = "var(--apagado)", getComputedStyle(e).color))(document.body.appendChild(document.createElement("i"))) }} : null)
        ({js_tarjeta("estado-fuentes")}?.querySelector(".tarjeta-cabecera .aviso-plegada"))''')
    comprobar('Plegables: «Estado de las fuentes» plegada con la lectura de prácticas fallida muestra el motivo corto con icono, en naranja (la flecha, gris)',
              fuentes.get('expandida') == 'false' and fuentes.get('cuerpoSeVe') is False and bool(aviso) and aviso['texto'] == 'Falló la lectura de prácticas'
              and aviso['icono'] and aviso['naranja'] and aviso['flechaGris'], f'{fuentes.get("visible")} {aviso}')
    await nav.evaluar('guardarAjuste({ avisoPracticas: null })')
    await nav.esperar(600)
    sin_aviso = await estado_tarjeta(nav, 'estado-fuentes')
    comprobar('Plegables: sin aviso, «Estado de las fuentes» plegada solo enseña su título',
              sin_aviso.get('expandida') == 'false' and sin_aviso.get('visible') == 'Estado de las fuentes', sin_aviso.get('visible'))

    # 3) «Sincronizar ahora» sin conector lleva a «Pegar filas de la Agenda»: la tarjeta plegada se abre sola, sin guardarlo
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(500)
    await nav.pulsar('#boton-sincronizar', 900)
    abierta = await estado_tarjeta(nav, 'estado-fuentes')
    foco = await nav.evaluar('document.activeElement && document.activeElement.dataset.claveFoco || ""')
    guardado = json.loads(await nav.evaluar(f'localStorage.getItem("{CLAVE_PLEGADOS}")') or '{}')
    comprobar('Plegables: «Sincronizar ahora» lleva el foco a «Pegar filas de la Agenda» abriendo «Estado de las fuentes», sin guardarlo como preferencia',
              abierta.get('expandida') == 'true' and abierta.get('cuerpoSeVe') is True and foco == 'pegar-excel' and guardado.get('estado-fuentes') is True,
              f'{abierta.get("expandida")} {foco} {guardado}')
    await nav.evaluar('location.reload()')
    await nav.esperar(1800)
    comprobar('Plegables: y al recargar «Estado de las fuentes» vuelve a salir plegada', (await estado_tarjeta(nav, 'estado-fuentes')).get('expandida') == 'false')

    await nav.evaluar(f'localStorage.removeItem("{CLAVE_PLEGADOS}"); guardarAjuste({{ nombreAlumnoExcel: {json.dumps(alumno_antes)} }}).then(() => {{ location.hash = "#hoy"; }})')
    await nav.esperar(600)

JS_LEER_DESPLEGABLES_INVENTADOS = """(() => {
    const t = document.querySelector('[data-plegable="desplegables-inventada"]');
    return t && { plegada: t.classList.contains("tarjeta-plegada"),
      abiertos: [...t.querySelectorAll("details[open]")].map(d => d.id), avisos: window.__desplegables.slice() };
})()"""


async def probar_desplegables_dentro(nav):
    """v30: desplegables dentro de otros, para toda la página. Con una sección inventada («Desplegables», que se quita
    al final): al plegar una tarjeta, los <details> de dentro se cierran (también uno dentro de otro) y se avisa a la
    sección (alCerrarDesplegables); al abrirla salen cerrados y se avisa (alAbrirTarjeta); al cerrar un <details>, los
    de dentro se cierran. Un menú de la cabecera no avisa de nada raro."""
    hash_antes = await nav.evaluar('location.hash')
    registrada = await evaluar_o_nada(nav, '''(() => {
        if (typeof registrarSeccion !== "function") return false;
        window.__desplegables = [];
        registrarSeccion({ id: "desplegables", titulo: "Desplegables", orden: 6, vista: async () => ({ cabecera: "<h1>Desplegables</h1>", cuerpo: `
            <section class="tarjeta" aria-labelledby="titulo-desplegables-inventada" data-plegable="desplegables-inventada">
              <h2 id="titulo-desplegables-inventada">Tarjeta inventada</h2>
              <details id="fuera"><summary>Fuera</summary><details id="dentro"><summary>Dentro</summary><p>Texto</p></details></details>
              <details id="suelto"><summary>Suelto</summary><p>Texto</p></details>
            </section>` }),
            enganches: {
                alCerrarDesplegables: (contenedor) => window.__desplegables.push("cerrar:" + (contenedor.id || contenedor.className)),
                alAbrirTarjeta: (tarjeta) => window.__desplegables.push("abrir:" + tarjeta.dataset.plegable) } });
        return true;
    })()''')
    await nav.evaluar('location.hash = "#desplegables"; 0')
    await nav.esperar(700)
    pulsar = lambda selector: nav.evaluar(f'document.querySelector({json.dumps(selector)}).click(); 0')

    # 1) Los tres abiertos; al plegar la tarjeta, se cierran todos (también el de dentro de otro) y se avisa una vez por
    #    la tarjeta (más una por cada <details> que se cierra, por su evento toggle); al abrirla, salen cerrados
    for selector in ('#fuera > summary', '#dentro > summary', '#suelto > summary'):
        await pulsar(selector)
    await nav.esperar(150)
    abiertos = await evaluar_o_nada(nav, JS_LEER_DESPLEGABLES_INVENTADOS) or {}
    await nav.evaluar('window.__desplegables.length = 0')
    await pulsar('[data-plegable="desplegables-inventada"] .boton-plegar')
    await nav.esperar(150)
    plegada = await evaluar_o_nada(nav, JS_LEER_DESPLEGABLES_INVENTADOS) or {}
    await nav.evaluar('window.__desplegables.length = 0')
    await pulsar('[data-plegable="desplegables-inventada"] .boton-plegar')
    await nav.esperar(150)
    reabierta = await evaluar_o_nada(nav, JS_LEER_DESPLEGABLES_INVENTADOS) or {}
    comprobar('Desplegables (v30): al plegar una tarjeta, sus <details> abiertos se cierran (también uno dentro de otro) y la sección se entera '
              '(alCerrarDesplegables con el cuerpo); al abrirla salen cerrados y se entera (alAbrirTarjeta)',
              sorted(abiertos.get('abiertos', [])) == ['dentro', 'fuera', 'suelto'] and plegada.get('plegada') is True and plegada.get('abiertos') == []
              and plegada.get('avisos', [None])[0] == 'cerrar:cuerpo-desplegables-inventada'
              and reabierta.get('plegada') is False and reabierta.get('abiertos') == [] and reabierta.get('avisos') == ['abrir:desplegables-inventada'],
              json.dumps([abiertos, plegada, reabierta], ensure_ascii=False))

    # 2) Al cerrar un <details>, el de dentro se cierra y se avisa con él; el suelto no cambia
    for selector in ('#fuera > summary', '#dentro > summary', '#suelto > summary'):
        await pulsar(selector)
    await nav.esperar(150)
    await nav.evaluar('window.__desplegables.length = 0')
    await pulsar('#fuera > summary')
    await nav.esperar(150)
    cerrado = await evaluar_o_nada(nav, JS_LEER_DESPLEGABLES_INVENTADOS) or {}
    await pulsar('#fuera > summary')
    await nav.esperar(150)
    reabierto = await evaluar_o_nada(nav, JS_LEER_DESPLEGABLES_INVENTADOS) or {}
    comprobar('Desplegables (v30): al cerrar un <details>, el de dentro se cierra y la sección se entera (alCerrarDesplegables con él); '
              'el de al lado no cambia; al volver a abrirlo, el de dentro sale cerrado',
              cerrado.get('abiertos') == ['suelto'] and cerrado.get('avisos', [None])[0] == 'cerrar:fuera'
              and sorted(reabierto.get('abiertos', [])) == ['fuera', 'suelto'], json.dumps([cerrado, reabierto], ensure_ascii=False))

    if registrada:
        await nav.evaluar('delete SECCIONES.desplegables; delete PAGINAS.desplegables; delete VISTAS.desplegables; delete window.__desplegables; 0')
    await nav.evaluar(f'localStorage.removeItem("{CLAVE_PLEGADOS}"); location.hash = {json.dumps(hash_antes or "#hoy")}; 0')
    await nav.esperar(600)


async def probar_pintado_sin_pisar(nav):
    """Un pintado viejo que tarda (por ejemplo el de Hoy al arrancar) no pisa a uno más nuevo (Estudios, porque se ha
    cambiado de página): la página enseña la de la dirección."""
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(600)
    h1 = await evaluar_o_nada(nav, '''(async () => {
        const real = leerDatosParaPintar;
        let llamadas = 0;
        // El primer pintado lee sus datos despacio; los siguientes, a su ritmo
        leerDatosParaPintar = async () => { const datos = await real(); if (llamadas++ === 0) await new Promise(r => setTimeout(r, 500)); return datos; };
        try {
            const viejo = pintarPagina();
            location.hash = "#estudios";
            const nuevo = pintarPagina();
            await Promise.all([viejo, nuevo]);
            await new Promise(r => setTimeout(r, 300));
            return document.querySelector("h1")?.textContent;
        } finally { leerDatosParaPintar = real; }
    })()''')
    comprobar('Pintado: uno viejo que tarda no pisa a uno más nuevo (la página es la de la dirección)', h1 == 'Estudios', str(h1))
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(600)

JS_SUBPESTANAS = '[...document.querySelectorAll(\'[role="tablist"] [role="tab"]\')].map(t => ({ id: t.dataset.subpestana, texto: t.textContent.trim(), seleccionada: t.getAttribute("aria-selected"), tabindex: t.tabIndex }))'
CLAVE_SUBPESTANA_AJUSTES = 'panel-dispositivo:subpestana:ajustes'


async def probar_subpestanas(nav):
    """7c: componente común de subpestañas (probado con Ajustes): roles ARIA, teclado, ruta, recuerdo por dispositivo,
    foco y una página sin subpestañas."""
    await nav.evaluar(f'localStorage.removeItem("{CLAVE_SUBPESTANA_AJUSTES}"); location.hash = "#ajustes/hogar"')
    await nav.esperar(700)
    comprobar('Subpestañas: un tablist con 6 tab y un tabpanel enlazado a la elegida',
              await nav.evaluar('document.querySelectorAll("[role=tablist] [role=tab]").length') == 6
              and await nav.evaluar('(p => p.getAttribute("role") === "tabpanel" && document.getElementById(p.getAttribute("aria-labelledby")).getAttribute("aria-selected") === "true"'
                                    ' && document.querySelector("[role=tab][aria-controls=\\"" + p.id + "\\"]") !== null)(document.querySelector("#contenido [role=tabpanel]"))'))
    pestanas = await nav.evaluar(JS_SUBPESTANAS)
    comprobar('Subpestañas: #ajustes/hogar abre ese grupo (aria-selected solo en Hogar; solo ella entra con Tab)',
              [p['id'] for p in pestanas if p['seleccionada'] == 'true'] == ['hogar'] and [p['id'] for p in pestanas if p['tabindex'] == 0] == ['hogar']
              and await nav.texto('#titulo-ajustes-grupo') == 'Hogar', str(pestanas))
    comprobar('Subpestañas: la ruta abierta se guarda en este dispositivo (fuera del Store y de la copia)',
              await nav.evaluar(f'localStorage.getItem("{CLAVE_SUBPESTANA_AJUSTES}")') == 'hogar'
              and await nav.evaluar('Object.keys(localStorage).filter(c => c.startsWith("panel:")).every(c => !localStorage.getItem(c).includes("subpestana"))')
              and await nav.evaluar('store.get("ajustes", "general").then(a => !JSON.stringify(a || {}).includes("subpestana"))'))
    # Teclado: el foco se queda en las pestañas (no salta al título) y la elegida cambia
    await nav.evaluar('document.querySelector("[role=tab][data-subpestana=hogar]").focus()')
    await pulsar_tecla(nav, 'ArrowRight', 39)
    comprobar('Subpestañas: → abre la siguiente (Hoy) y el foco se queda en su pestaña, no en el título',
              await nav.evaluar('location.hash') == '#ajustes/hoy' and await nav.evaluar('document.activeElement.dataset.subpestana') == 'hoy'
              and await nav.texto('#titulo-ajustes-grupo') == 'Hoy')
    await pulsar_tecla(nav, 'ArrowLeft', 37)
    comprobar('Subpestañas: ← vuelve a la anterior (Hogar)', await nav.evaluar('document.activeElement.dataset.subpestana') == 'hogar' and await nav.texto('#titulo-ajustes-grupo') == 'Hogar')
    await pulsar_tecla(nav, 'End', 35)
    comprobar('Subpestañas: Fin va a la última (Este dispositivo)', await nav.evaluar('document.activeElement.dataset.subpestana') == 'dispositivo'
              and await nav.evaluar('location.hash') == '#ajustes/dispositivo')
    await pulsar_tecla(nav, 'Home', 36)
    comprobar('Subpestañas: Inicio va a la primera (Fuentes y copias)', await nav.evaluar('document.activeElement.dataset.subpestana') == 'fuentes'
              and await nav.texto('#titulo-ajustes-grupo') == 'Fuentes y copias')
    await pulsar_tecla(nav, 'ArrowLeft', 37)
    comprobar('Subpestañas: ← desde la primera da la vuelta a la última', await nav.evaluar('document.activeElement.dataset.subpestana') == 'dispositivo')
    await nav.pulsar('[role="tab"][data-subpestana="estudios"]', 700)
    comprobar('Subpestañas: pulsar una pestaña la abre y el foco se queda en ella', await nav.evaluar('document.activeElement.dataset.subpestana') == 'estudios'
              and await nav.evaluar('document.querySelector("[role=tab][aria-selected=true]").dataset.subpestana') == 'estudios')
    # Cambiar de subpestaña con el botón «atrás» (sin tecla ni clic en una pestaña) tampoco lleva el foco al título
    await nav.evaluar('document.querySelector("[role=tab][data-subpestana=hoy]").focus(); history.back()')
    await nav.esperar(700)
    comprobar('Subpestañas: cambiar solo de subpestaña no enfoca el título de la página', await nav.evaluar('document.activeElement.tagName') != 'H1'
              and await nav.evaluar('document.activeElement === document.querySelector("h1")') is False)
    # Recuerdo: #ajustes abre la última elegida; un valor guardado inválido, la primera
    await nav.evaluar('location.hash = "#ajustes/proyectos"')
    await nav.esperar(500)
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(500)
    await nav.evaluar('location.hash = "#ajustes"')
    await nav.esperar(700)
    comprobar('Subpestañas: #ajustes abre la última elegida (Proyectos)', await nav.texto('#titulo-ajustes-grupo') == 'Proyectos' and await nav.evaluar('location.hash') == '#ajustes')
    await nav.evaluar(f'localStorage.setItem("{CLAVE_SUBPESTANA_AJUSTES}", "no-existe"); location.hash = "#hoy"')
    await nav.esperar(500)
    await nav.evaluar('location.hash = "#ajustes"')
    await nav.esperar(700)
    comprobar('Subpestañas: valor guardado inválido, abre la primera', await nav.texto('#titulo-ajustes-grupo') == 'Fuentes y copias')
    await nav.evaluar('location.hash = "#ajustes/no-existe"')
    await nav.esperar(700)
    comprobar('Subpestañas: subpestaña inválida en la ruta, abre la primera', await nav.texto('#titulo-ajustes-grupo') == 'Fuentes y copias')
    # Entrada animada solo al cambiar de subpestaña (no al repintar por datos)
    await nav.evaluar('document.querySelector("[role=tab][data-subpestana=estudios]").click()')
    await nav.esperar(300)
    comprobar('Subpestañas: al cambiar de subpestaña las tarjetas entran (clase «entrando»)', await nav.evaluar('document.querySelector("#contenido").classList.contains("entrando")'))
    # Ya todas las páginas tienen subpestañas: Estudios (la última en dividirse) lleva su barra y su panel
    await nav.evaluar('location.hash = "#estudios"')
    await nav.esperar(700)
    comprobar('Subpestañas: Estudios (7d) lleva barra y panel', await nav.evaluar('!!document.querySelector("#contenido [role=tablist]") && !!document.querySelector("#contenido [role=tabpanel]")')
              and await nav.texto('h1') == 'Estudios')
    await nav.evaluar(f'localStorage.removeItem("{CLAVE_SUBPESTANA_AJUSTES}"); location.hash = "#hoy"')
    await nav.esperar(500)


async def probar_subpestana_activa_visible_en_movil(nav):
    """7d: en un móvil estrecho la barra de subpestañas de Estudios se desplaza hasta la pestaña activa (sin mover la página)."""
    await nav.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL_ESTRECHO, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
    medir = ('(() => { const r = document.querySelector(".subpestanas [aria-selected=true]").getBoundingClientRect();'
             ' return { izq: r.left, der: r.right, ancho: innerWidth, scrollY: window.scrollY, barra: document.querySelector(".subpestanas").scrollLeft }; })()')
    for subpestana in ('fuentes', 'semana'):
        await nav.evaluar('location.hash = "#hoy"; 0')
        await nav.esperar(400)
        await nav.evaluar(f'location.hash = "#estudios/{subpestana}"; 0')
        await nav.esperar(700)
        caja = await nav.evaluar(medir)
        comprobar(f'Subpestañas (7d): en {ANCHO_MOVIL_ESTRECHO} px, #estudios/{subpestana} deja su pestaña dentro de la pantalla y la página en su sitio',
                  caja['izq'] >= -0.5 and caja['der'] <= caja['ancho'] + 0.5 and caja['scrollY'] == 0, json.dumps(caja))
    await nav.enviar('Emulation.clearDeviceMetricsOverride')
    await nav.evaluar('location.hash = "#hoy"; 0')
    await nav.esperar(500)


async def probar_detalle_y_salto_entre_subpestanas(nav):
    """7d: `detalle` en registrarSeccion (un id que no es subpestaña se pinta sin barra y la vista lo recibe) e
    irASubpestana (salto entre partes con foco, también a una tarjeta plegada). Con una sección inventada («Partes»)."""
    registrada = await evaluar_o_nada(nav, '''(() => {
        if (typeof registrarSeccion !== "function") return false;
        registrarSeccion({ id: "partes", titulo: "Partes", orden: 7, detalle: true,
            subpestanas: [{ id: "uno", titulo: "Uno" }, { id: "dos", titulo: "Dos" }],
            vista: async (datos, id, subpestana) => ({ cabecera: "<h1>Partes</h1>", cuerpo: `
              <p id="recibido" data-id="${id}" data-sub="${subpestana}">x</p>
              <section class="tarjeta" aria-labelledby="titulo-partes" data-plegable="partes-inventada">
                <h2 id="titulo-partes">Tarjeta</h2><button type="button" id="destino-partes" data-clave-foco="destino-partes">Destino</button>
              </section>` }) });
        return true;
    })()''')
    datos_ruta = '''(() => ({ barra: !!document.querySelector("#contenido [role=tablist]"), panel: !!document.querySelector("#contenido [role=tabpanel]"),
        id: document.querySelector("#recibido")?.dataset.id, sub: document.querySelector("#recibido")?.dataset.sub }))()'''
    await nav.evaluar('localStorage.removeItem("panel-dispositivo:subpestana:partes"); location.hash = "#partes/dos"; 0')
    await nav.esperar(700)
    con_barra = await evaluar_o_nada(nav, datos_ruta) or {}
    await nav.evaluar('location.hash = "#partes/caso-1"; 0')
    await nav.esperar(700)
    detalle = await evaluar_o_nada(nav, datos_ruta) or {}
    recordada = await nav.evaluar('localStorage.getItem("panel-dispositivo:subpestana:partes")')
    comprobar('Detalle (7d): #x/<subpestaña> lleva barra y panel; #x/<id> (sección con detalle) se pinta sin ellos, la vista recibe el id y subpestana null, y no se recuerda nada nuevo',
              registrada and con_barra.get('barra') and con_barra.get('panel') and con_barra.get('sub') == 'dos'
              and not detalle.get('barra') and not detalle.get('panel') and detalle.get('id') == 'caso-1' and detalle.get('sub') == 'null' and recordada == 'dos',
              json.dumps([con_barra, detalle, recordada]))
    # Desde la otra parte: cambia la ruta y el foco llega al elemento, aunque esté en una tarjeta plegada
    await nav.evaluar('location.hash = "#partes/uno"; 0')
    await nav.esperar(700)
    await nav.evaluar('document.querySelector("[data-plegable=partes-inventada] .boton-plegar").click(); 0')
    await nav.esperar(200)
    await nav.evaluar('irASubpestana("partes", "dos", "destino-partes"); 0')
    await nav.esperar(700)
    desde_otra = await nav.evaluar('({ hash: location.hash, foco: document.activeElement.id })')
    # Desde la misma parte: no toca la ruta, solo mueve el foco (y abre la tarjeta si estaba plegada)
    await nav.evaluar('document.querySelector("[data-plegable=partes-inventada] .boton-plegar").click(); document.activeElement.blur(); 0')
    await nav.esperar(200)
    await nav.evaluar('window.__rutaAntes = location.hash; irASubpestana("partes", "dos", "destino-partes"); 0')
    await nav.esperar(300)
    misma = await nav.evaluar('({ hash: location.hash, igual: location.hash === window.__rutaAntes, foco: document.activeElement.id })')
    comprobar('irASubpestana (7d): desde otra parte cambia la ruta y deja el foco en el elemento; desde la misma solo mueve el foco',
              desde_otra == {'hash': '#partes/dos', 'foco': 'destino-partes'} and misma.get('igual') and misma.get('foco') == 'destino-partes',
              json.dumps([desde_otra, misma]))
    await nav.evaluar('delete SECCIONES.partes; delete PAGINAS.partes; delete VISTAS.partes; localStorage.removeItem("panel-dispositivo:subpestana:partes"); location.hash = "#hoy"; 0')
    await nav.esperar(500)


async def probar_pagina_ajustes(nav, carpeta):
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(600)
    comprobar('Ajustes: enlace en la barra lateral, justo antes de A− A+', await nav.evaluar('(m => m.parentElement.matches(".cabecera .panel-mas") && m.nextElementSibling.matches(".tamano-texto"))(document.querySelector("#enlace-ajustes"))')
              and await nav.se_ve('#enlace-ajustes') and await nav.evaluar('document.querySelector("#enlace-ajustes").getAttribute("href")') == '#ajustes')
    await nav.evaluar('localStorage.removeItem("panel-dispositivo:subpestana:ajustes")')   # Sin grupo recordado: abre el primero
    await nav.pulsar('#enlace-ajustes', 700)
    comprobar('Ajustes se marca como página actual y abre Fuentes y copias', await nav.evaluar('document.querySelector("#enlace-ajustes").getAttribute("aria-current")') == 'page'
              and await nav.texto('#titulo-ajustes-grupo') == 'Fuentes y copias')
    pestanas = await nav.evaluar(JS_SUBPESTANAS)
    comprobar('Grupos de Ajustes: uno por página, en orden, y al final «Este dispositivo»', [p['texto'] for p in pestanas] == ['Fuentes y copias', 'Estudios', 'Proyectos',
              'Hogar', 'Hoy', 'Este dispositivo'] and [p['id'] for p in pestanas] == ['fuentes', 'estudios', 'proyectos', 'hogar', 'hoy', 'dispositivo'], str(pestanas))
    await nav.pulsar('[role="tab"][data-subpestana="estudios"]', 700)
    comprobar('Elegir un grupo abre Ajustes en ese grupo', await nav.evaluar('location.hash') == '#ajustes/estudios'
              and await nav.texto('#titulo-ajustes-grupo') == 'Estudios')
    comprobar('El grupo elegido va marcado', await nav.evaluar('document.querySelector(\'[role="tablist"] [aria-selected="true"]\').textContent.trim()') == 'Estudios')
    comprobar('Sin menú «Enlaces» en la barra: sus enlaces se editan y abren en Fuentes y copias', not await nav.se_ve('#menu-enlaces') and not await nav.evaluar('!!document.querySelector("#menu-enlaces")'))
    comprobar('Por defecto: todos los ajustes con su valor por defecto', await nav.evaluar('DEFINICION_AJUSTES.every(d => valorAjuste(d.id) === d.porDefecto)'))

    # Cada grupo: cada ajuste con campo, descripción, mínimo y máximo y «Valor por defecto»
    for grupo in GRUPOS_AJUSTES:
        await nav.evaluar(f'location.hash = "#ajustes/{grupo}"')
        await nav.esperar(500)
        completos = await nav.evaluar('DEFINICION_AJUSTES.filter(d => d.grupo === "' + grupo + '").every(d => {'
                                      ' const ayuda = document.querySelector("#ayuda-ajuste-" + d.id).textContent;'
                                      ' return !!document.querySelector("#ajuste-" + d.id) && ayuda.includes(d.descripcion) && (ayuda.includes("De ") || ayuda.includes("Cualquier día"))'
                                      ' && !!document.querySelector(\'[data-accion="ajuste-por-defecto"][data-ajuste="\' + d.id + \'"]\') && !!document.querySelector(\'label[for="ajuste-\' + d.id + \'"]\');'
                                      '}) && DEFINICION_AJUSTES.some(d => d.grupo === "' + grupo + '")')
        comprobar(f'Grupo «{grupo}»: cada ajuste con etiqueta, descripción, mínimo y máximo y «Valor por defecto»', completos)
    await nav.evaluar('location.hash = "#ajustes/fuentes"')
    await nav.esperar(500)
    comprobar('Fuentes y copias: también los enlaces', await nav.se_ve('#form-enlaces'))
    await nav.evaluar('localStorage.removeItem("panel-dispositivo:subpestana:ajustes"); location.hash = "#ajustes"')
    await nav.esperar(500)
    comprobar('Sin grupo en la dirección ni recordado: Fuentes y copias', await nav.texto('#titulo-ajustes-grupo') == 'Fuentes y copias')

    # Validación: fuera de rango, no numérico y «Examen cerca» mayor que «Exámenes»
    await nav.evaluar('location.hash = "#ajustes/estudios"')
    await nav.esperar(500)
    await enviar_grupo(nav, {'diasExamenes': '100', 'notaAprobado': '11', 'diasProximosEstudios': 'siete'})
    errores = await nav.evaluar('[...document.querySelectorAll(".formulario-ajustes .error-campo:not([hidden])")].map(e => e.dataset.error + ": " + e.textContent)')
    comprobar('Ajustes fuera de rango o mal escritos: error en cada uno y no se guarda', len(errores) == 3 and any('entre 7 días y 90 días' in e for e in errores)
              and await nav.evaluar('!(ajustesEnMemoria.valores && Object.keys(ajustesEnMemoria.valores).length)') and await nav.evaluar('document.activeElement.name') == 'notaAprobado', str(errores))
    await enviar_grupo(nav, {'diasExamenes': '10', 'notaAprobado': '5', 'diasProximosEstudios': '7', 'diasExamenCerca': '20'})
    comprobar('«Examen cerca» no puede pasar de «Exámenes»', 'No puede ser más que «Exámenes» (10 días)' in await nav.texto('[data-error="diasExamenCerca"]')
              and await nav.evaluar('valorAjuste("diasExamenes")') == 30)
    await enviar_grupo(nav, {'diasExamenes': '30', 'diasExamenCerca': '7', 'notaAprobado': '6,5', 'diasProximosEstudios': '10'})
    comprobar('Guardar: solo se guardan los cambiados (la nota en décimas)', await nav.evaluar('ajustesEnMemoria.valores') == {'notaAprobado': 65, 'diasProximosEstudios': 10}
              and 'guardados' in await nav.texto('#notificacion'))
    comprobar('Los cambiados llevan «Cambiado»', 'Cambiado' in await nav.texto('label[for="ajuste-notaAprobado"]') and 'Cambiado' not in await nav.texto('label[for="ajuste-diasExamenes"]'))
    await nav.pulsar('[data-accion="ajuste-por-defecto"][data-ajuste="diasProximosEstudios"]', 500)
    comprobar('«Valor por defecto» de un ajuste: vuelve a 7 y el foco sigue en el botón', await nav.evaluar('valorAjuste("diasProximosEstudios")') == 7
              and await nav.evaluar('document.activeElement.dataset.ajuste') == 'diasProximosEstudios' and await nav.evaluar('ajustesEnMemoria.valores') == {'notaAprobado': 65})
    await nav.pulsar('[data-accion="restaurar-ajustes"]', 300)
    comprobar('«Restaurar todo» pide confirmación', await dialogo_abierto(nav))
    await nav.pulsar_opcion_dialogo(0, 700)
    comprobar('«Restaurar todo»: todo a sus valores por defecto (los enlaces se quedan)', await nav.evaluar('store.get("ajustes", "general").then(a => !a.valores && !a.reglasTipo && "enlaces" in a)')
              and await nav.evaluar('DEFINICION_AJUSTES.every(d => valorAjuste(d.id) === d.porDefecto)'))
    await nav.captura(os.path.join(carpeta, 'ajustes-escritorio.png'))

    # Móvil: Ajustes y A−/A+ tras el botón «Más» de la barra superior
    await nav.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL_ESTRECHO, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
    await nav.evaluar('location.reload()')
    await nav.esperar(1500)
    cerrado = not await nav.se_ve('#enlace-ajustes') and await nav.evaluar('document.querySelector("#boton-mas").getAttribute("aria-expanded")') == 'false'
    await nav.pulsar('#boton-mas', 300)
    comprobar('Móvil: «Más» enseña Ajustes y A− A+ (cerrado, no se ven)', cerrado and await nav.se_ve('#enlace-ajustes') and await nav.se_ve('#texto-mayor')
              and await nav.evaluar('document.querySelector("#boton-mas").getAttribute("aria-expanded")') == 'true')
    await nav.evaluar('localStorage.removeItem("panel-dispositivo:subpestana:ajustes")')
    await nav.pulsar('#enlace-ajustes', 700)
    comprobar('Móvil: el enlace lleva a Ajustes y cierra «Más»', await nav.texto('#titulo-ajustes-grupo') == 'Fuentes y copias' and not await nav.se_ve('#enlace-ajustes'))
    await nav.pulsar('[role="tab"][data-subpestana="hogar"]', 700)
    comprobar('Móvil: el grupo elegido en la página', await nav.texto('#titulo-ajustes-grupo') == 'Hogar')
    for grupo in GRUPOS_AJUSTES:
        await nav.evaluar(f'location.hash = "#ajustes/{grupo}"')
        await nav.esperar(500)
        ancho = await nav.evaluar('document.documentElement.scrollWidth')
        # Margen de medio píxel: el navegador a veces mide 43,99997 px en una caja de 44 px (redondeo, no un fallo)
        pequenos = await nav.evaluar(f'[...document.querySelectorAll("main button, main select, main input:not([type=checkbox]):not([type=radio]), main .opciones-chip span, main .casilla")].filter(e => e.offsetParent).filter(e => e.getBoundingClientRect().height < {TOQUE_MINIMO_PX} - 0.5).map(e => ({{ etiqueta: e.tagName, id: e.id, tipo: e.type, nombre: e.name, clases: e.className, alto: e.getBoundingClientRect().height, grupo: document.querySelector("#titulo-ajustes-grupo")?.textContent, hash: location.hash }}))')
        comprobar(f'Ajustes «{grupo}» en móvil: sin scroll horizontal y objetivos ≥ {TOQUE_MINIMO_PX} px', ancho <= ANCHO_MOVIL_ESTRECHO and not pequenos, f'{ancho} {json.dumps(pequenos[:4], ensure_ascii=False)}')
    await nav.captura(os.path.join(carpeta, 'ajustes-movil.png'))
    await nav.enviar('Emulation.clearDeviceMetricsOverride')
    await nav.evaluar('location.reload()')
    await nav.esperar(1500)


async def avisos_de_nota(nav, aprobado):
    """Pone la nota de aprobado (en décimas) y devuelve cuántas notas salen «por debajo», o -1 si algo no cuadra
    (aviso de cada media, texto de cada nota o la marca de las barras)."""
    await poner_ajustes(nav, {'notaAprobado': aprobado})
    texto = f'por debajo de {aprobado // 10},{aprobado % 10}'
    return await nav.evaluar('(() => {'
                             ' const decimas = (e) => Math.round(Number(e.textContent.trim().split(" ")[0].replace(",", ".")) * 10);'
                             ' const medias = [...document.querySelectorAll(".lista-categorias .fila-categoria")];'
                             f' const bien = medias.length > 0 && medias.every(f => !!f.querySelector("svg") === (decimas(f.querySelector(".importe")) < {aprobado}));'
                             f' const textos = [...document.querySelectorAll(".fila-nota")].filter(f => f.textContent.includes("{texto}")).length;'
                             f' const conNota = [...document.querySelectorAll(".fila-nota .nota-valor")].filter(n => decimas(n) < {aprobado}).length;'
                             ' const marca = document.querySelector(".lista-categorias").style.getPropertyValue("--marca-aprobado");'
                             f' return bien && textos === conNota && marca === "{aprobado}%" ? conNota : -1;'
                             '})()')


async def probar_efecto_ajustes(nav):
    """Una prueba por cada ajuste que cambia un cálculo: se cambia el valor y se comprueba que se respeta."""
    hoy = await nav.evaluar('obtenerHoy()')

    # Fuentes y copias
    await poner_ajustes(nav, {'diasFuenteDesactualizada': 3})
    await abrir_subpestana_estudios(nav, 'fuentes', 100)
    await nav.evaluar(js_ultimas_lecturas(3, 2))
    await nav.esperar(600)
    comprobar('Ajuste «Aviso de fuente sin leer» = 3: desde 3 días, desactualizada', await texto_linea_estado(nav) == 'Excel: hace 3 días · desactualizado · Canvas: hace 2 días')
    await poner_ajustes(nav, {'diasAvisoCopia': 3})
    await nav.evaluar('guardarAjuste({ ultimaCopia: sumarDias(obtenerHoy(), -3) }).then(pintarCabecera)')
    await nav.esperar(300)
    con_aviso = await nav.evaluar('!!document.querySelector(".aviso-copia")')
    await nav.evaluar('guardarAjuste({ ultimaCopia: sumarDias(obtenerHoy(), -2) }).then(pintarCabecera)')
    await nav.esperar(300)
    comprobar('Ajuste «Recordatorio de copia» = 3: aviso a los 3 días, no a los 2', con_aviso and not await nav.evaluar('!!document.querySelector(".aviso-copia")'))

    # Estudios: nota de aprobado (avisos de las notas, de las medias y marca de las barras), en Asignaturas
    await abrir_subpestana_estudios(nav, 'asignaturas')
    por_debajo_9 = await avisos_de_nota(nav, 90)
    por_debajo_5 = await avisos_de_nota(nav, 50)
    comprobar('Ajuste «Nota de aprobado» = 9,0: medias y notas con aviso, «por debajo de 9,0» y la marca en el 9', por_debajo_9 > por_debajo_5 >= 0, f'{por_debajo_9} {por_debajo_5}')
    comprobar('Ajuste «Nota de aprobado»: la lógica', await nav.evaluar('guardarValoresAjustes({ notaAprobado: 90 }).then(() => estaPorDebajoDelAprobado(85) && !estaPorDebajoDelAprobado(90))'))
    await restaurar_ajustes(nav)

    # Próximos días y exámenes (subpestaña Semana)
    await abrir_subpestana_estudios(nav, 'semana')
    await poner_ajustes(nav, {'diasProximosEstudios': 3})
    comprobar('Ajuste «Próximos días» (Estudios) = 3: tres días y el título', await nav.evaluar('document.querySelectorAll("[aria-labelledby=titulo-proximos-estudios] .dia-proximo").length') == 3
              and await nav.texto('#titulo-proximos-estudios') == 'Próximos 3 días')
    lejano = await nav.evaluar('crearTarea({ titulo: "Examen lejano de ajustes", categoria: "estudios", tipo: "examen", fecha: sumarDias(obtenerHoy(), 20), evaluable: true })')
    cercano = await nav.evaluar('crearTarea({ titulo: "Examen cercano de ajustes", categoria: "estudios", tipo: "examen", fecha: sumarDias(obtenerHoy(), 3), evaluable: true })')
    await nav.esperar(500)

    async def examenes():
        return await nav.evaluar('[...document.querySelectorAll(".lista-examenes .examen-titulo")].map(e => e.textContent)')
    con_30 = await examenes()
    await poner_ajustes(nav, {'diasExamenes': 7})
    con_7 = await examenes()
    comprobar('Ajuste «Exámenes» = 7: el examen a 20 días sale con 30 y no con 7', any('Examen lejano' in e for e in con_30) and not any('Examen lejano' in e for e in con_7)
              and any('Examen cercano' in e for e in con_7) and await nav.texto('#titulo-examenes') == 'Exámenes de los próximos 7 días')

    async def naranja():
        return await nav.evaluar('!![...document.querySelectorAll(".examen")].find(e => e.textContent.includes("Examen cercano")).querySelector(".fecha-atencion")')
    con_7_cerca = await naranja()
    await poner_ajustes(nav, {'diasExamenCerca': 2})
    comprobar('Ajuste «Examen cerca» = 2: el examen a 3 días deja de ir en naranja', con_7_cerca and not await naranja() and 'faltan 2 días o menos' in await nav.texto('[aria-labelledby=titulo-examenes]'))
    await nav.evaluar(f'borrarTarea("{lejano["id"]}").then(() => borrarTarea("{cercano["id"]}"))')
    await abrir_subpestana_estudios(nav, 'progreso')
    await poner_ajustes(nav, {'semanasCumplirATiempo': 6})
    comprobar('Ajuste «Semanas de Cumplir a tiempo» = 6: seis semanas en la gráfica y su tabla',
              await nav.evaluar('store.list("tasks").then(l => calcularCumplirPorSemana(tareasDeEstudios(l), obtenerHoy()).length)') == 6
              and await nav.evaluar('document.querySelectorAll("[aria-labelledby=titulo-cumplir] table tr").length') == 6)
    await restaurar_ajustes(nav)

    # Proyectos
    proyecto = f'{{ id: "p", estado: "en-curso", nombre: "De prueba", ultimaActividad: sumarDias("{hoy}", -5) }}'
    antes = await nav.evaluar(f'estaInactivo({proyecto}, "{hoy}")')
    await poner_ajustes(nav, {'diasInactividad': 3})
    comprobar('Ajuste «Proyecto inactivo» = 3: con 5 días ya está inactivo (y el aviso lo dice)', not antes and await nav.evaluar(f'estaInactivo({proyecto}, "{hoy}")')
              and 'a los 3 días sin actividad' in await nav.evaluar(f'htmlAvisosInactividad({{ proyectos: [{proyecto}] }}, "{hoy}")'))
    await poner_ajustes(nav, {'semanasGraficaPasos': 8})
    await nav.evaluar('location.hash = "#proyectos/seguimiento"')
    await nav.esperar(700)
    comprobar('Ajuste «Semanas de Pasos completados» = 8: ocho semanas', await nav.evaluar('store.list("pasos").then(l => contarPasosPorSemana(l, obtenerHoy()).length)') == 8
              and await nav.evaluar('[...document.querySelectorAll("table")].find(t => t.caption && t.caption.textContent === "Pasos completados por semana").querySelectorAll("tr").length') == 8)
    # Día de revisión: se simula un día de la semana que viene (esta semana puede tener ya la revisión guardada)
    dia = await nav.evaluar('sumarDias(obtenerHoy(), 7)')
    await nav.evaluar(f'simularHoy("{dia}")')
    numero, nombre = await nav.evaluar(f'[diaDeLaSemana("{dia}"), DIAS_SEMANA[diaDeLaSemana("{dia}")]]')
    otro = (numero + 1) % 7
    nombre_otro = await nav.evaluar(f'DIAS_SEMANA[{otro}]')
    await poner_ajustes(nav, {'diaRevisionProyectos': numero})
    comprobar(f'Ajuste «Día de la revisión semanal» = {nombre}: «Toca hoy · {nombre}» en Proyectos', f'Toca hoy · {nombre}' in await nav.texto('#titulo-revision + *'))
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(700)
    comprobar(f'… y el aviso en Hoy («Hoy es {nombre}»)', f'Hoy es {nombre}: toca la revisión semanal' in await nav.texto('main'))
    await poner_ajustes(nav, {'diaRevisionProyectos': otro})
    comprobar(f'Con el día de revisión en {nombre_otro}: hoy no hay aviso en Hoy', 'toca la revisión semanal' not in await nav.texto('main'))
    await nav.evaluar('location.hash = "#proyectos/seguimiento"')
    await nav.esperar(700)
    comprobar(f'… y Proyectos dice cuándo toca ({nombre_otro})', 'Toca hoy' not in await nav.texto('#titulo-revision + *') and nombre_otro in await nav.texto('#titulo-revision + *'))

    # Hogar (sin los gastos variables de esa semana que dejaron otras pruebas: desde I-16 quitan el aviso)
    apartados = await apartar_gastos_de_la_semana(nav, dia)
    await poner_ajustes(nav, {'diaRevisionHogar': numero})
    await nav.evaluar('location.hash = "#hogar/tareas"')
    await nav.esperar(700)
    comprobar(f'Ajuste «Día de la revisión de Hogar» = {nombre}: «Toca hoy» en Hogar', await nav.se_ve('.aviso-toca-hoy') and f'Hoy es {nombre}: toca repasar el balance' in await nav.texto('main'))
    await poner_ajustes(nav, {'diaRevisionHogar': otro})
    comprobar(f'Con el día de Hogar en {nombre_otro}: sin «Toca hoy»', not await nav.evaluar('!!document.querySelector(".aviso-toca-hoy")'))
    await nav.evaluar('simularHoy(null)')
    await devolver_gastos(nav, apartados)
    semana = '["2030-01-07", "2030-01-08", "2030-01-09", "2030-01-10", "2030-01-11", "2030-01-12", "2030-01-13"]'
    await poner_ajustes(nav, {'diaRevisionHogar': 3})
    comprobar('Día de Hogar = miércoles: los platos nuevos se deciden desde el miércoles (la semana sigue de lunes a domingo)',
              not await nav.evaluar(f'tocaDecidirPlatosNuevos({semana}, "2030-01-08")') and await nav.evaluar(f'tocaDecidirPlatosNuevos({semana}, "2030-01-09")'))
    antes = await nav.evaluar('calcularEstadoDisponible(6000, 10000)')
    await poner_ajustes(nav, {'umbralGastoVariable': 50})
    comprobar('Ajuste «Aviso del gasto variable» = 50 %: con el 60 % gastado ya está «cerca»', antes == 'normal' and await nav.evaluar('calcularEstadoDisponible(6000, 10000)') == 'cerca'
              and await nav.evaluar('calcularEstadoDisponible(4900, 10000)') == 'normal')

    # Hoy
    await poner_ajustes(nav, {'diasProximosHoy': 3})
    comprobar('Ajuste «Próximas tareas» (Hoy) = 3 días más hoy', await nav.evaluar('store.list("tasks").then(l => calcularProximosDias(l, obtenerHoy()).dias.length)') == 4)
    await poner_ajustes(nav, {'segundosDeshacer': 30})
    comprobar('Ajuste «Tiempo para Deshacer» = 30 s (los avisos sin botón siguen igual)', await nav.evaluar('duracionNotificacion(true)') == 30000
              and await nav.evaluar('duracionNotificacion(false)') == await nav.evaluar('DURACION_NOTIFICACION_MS'))
    comprobar('«Tiempo para Deshacer»: hasta 60 s', await nav.evaluar('validarValoresAjustes({ segundosDeshacer: 61 }).length') == 1 and await nav.evaluar('validarValoresAjustes({ segundosDeshacer: 60 }).length') == 0)
    await restaurar_ajustes(nav)
    await nav.evaluar(js_ultimas_lecturas(0, 0))


async def importar_copia_de_prueba(nav, copia):
    await nav.evaluar('pedirFicheroJSON = async () => (' + json.dumps(copia) + ')')
    await nav.evaluar('importarCopia(); 0')
    await nav.esperar(400)
    if await nav.evaluar('document.querySelector("#dialogo").open'):
        await nav.pulsar_opcion_dialogo(0, 1500)
    await nav.esperar(800)


async def probar_copia_ajustes(nav):
    await nav.evaluar('window.descargasDePrueba = []; descargarFichero = (nombre, contenido) => window.descargasDePrueba.push({ nombre, contenido }); 0')
    await poner_ajustes(nav, {'diasExamenes': 14, 'notaAprobado': 60})
    await nav.evaluar('guardarAjuste({ reglasTipo: [{ id: "r", palabras: ["quiz"], tipo: "examen", evaluable: true }], canvasEvaluable: false })')
    await nav.evaluar('exportarCopia()')
    copia = json.loads(await nav.evaluar('window.descargasDePrueba.find(d => d.nombre.endsWith(".json")).contenido'))
    general = next(a for a in copia['colecciones']['ajustes'] if a['id'] == 'general')
    comprobar('La copia lleva los ajustes y las reglas, y sigue en la versión 3', copia['version'] == 3 and general['valores'] == {'diasExamenes': 14, 'notaAprobado': 60}
              and general['reglasTipo'][0]['palabras'] == ['quiz'] and general['canvasEvaluable'] is False)
    await restaurar_ajustes(nav)
    await importar_copia_de_prueba(nav, copia)
    comprobar('Importar la copia devuelve los ajustes y las reglas', await nav.evaluar('[valorAjuste("diasExamenes"), valorAjuste("notaAprobado"), canvasEsEvaluable(), reglasTipoActuales()[0].palabras[0]]') == [14, 60, False, 'quiz'])
    # Copias antiguas (sin los ajustes nuevos): valores y reglas por defecto
    for version in [1, 2, 3]:
        antigua = json.loads(json.dumps(copia))
        antigua['version'] = version
        for ajustes in antigua['colecciones']['ajustes']:
            for campo in ['valores', 'reglasTipo', 'canvasEvaluable']:
                ajustes.pop(campo, None)
        if version == 1:
            del antigua['version']
        await importar_copia_de_prueba(nav, antigua)
        comprobar(f'Copia antigua (versión {version}) sin ajustes: valores y reglas por defecto',
                  await nav.evaluar('DEFINICION_AJUSTES.every(d => valorAjuste(d.id) === d.porDefecto) && reglasTipoActuales() === REGLAS_TIPO_POR_DEFECTO && canvasEsEvaluable()'))
    # Copia manipulada: lo que no vale se ignora
    rara = json.loads(json.dumps(copia))
    for ajustes in rara['colecciones']['ajustes']:
        if ajustes['id'] == 'general':
            ajustes['valores'] = {'diasExamenes': 500, 'notaAprobado': 'cinco', 'diasInactividad': 3.5, 'diaRevisionHogar': 2, 'inventado': 4}
            ajustes['reglasTipo'] = [{'palabras': [], 'tipo': 'examen', 'evaluable': True}, {'palabras': ['quiz'], 'tipo': 'otro', 'evaluable': True},
                                     {'id': 'b', 'palabras': ['bien'], 'tipo': 'entrega', 'evaluable': False}]
            ajustes['canvasEvaluable'] = 'sí'
    await importar_copia_de_prueba(nav, rara)
    comprobar('Copia con valores raros: se ignoran (y se usan los de por defecto); los buenos se quedan',
              await nav.evaluar('[valorAjuste("diasExamenes"), valorAjuste("notaAprobado"), valorAjuste("diasInactividad"), valorAjuste("diaRevisionHogar"), reglasTipoActuales().map(r => r.palabras[0]), canvasEsEvaluable()]')
              == [30, 50, 14, 2, ['bien'], True])
    await nav.evaluar('location.hash = "#ajustes/estudios"')
    await nav.esperar(700)
    comprobar('… y la página Ajustes se pinta sin errores con esos datos', await nav.evaluar('document.querySelector("#ajuste-diasExamenes").value') == '30')
    await restaurar_ajustes(nav)


async def probar_migracion_base_compartida(nav):
    """(1) En la base compartida, migrarDatosGuardados no convierte ni reescribe nada: solo apunta la versión."""
    await nav.evaluar('''(async () => {
        await store.set("ingresos", "viejo-6a", { id: "viejo-6a", mes: "2026-11", concepto: "Viejo", importe: 5, cobrado: false });
        await guardarAjuste({ versionDatos: 1 });
        // Se cuentan las escrituras que hace la migración
        window.escriturasMigracion = [];
        window.storeSinEspia = store;
        store = { ...storeSinEspia,
            set: (c, id, d) => { escriturasMigracion.push(c + "/" + id); return storeSinEspia.set(c, id, d); },
            update: (c, id, d) => { escriturasMigracion.push(c + "/" + id); return storeSinEspia.update(c, id, d); },
            remove: (c, id) => { escriturasMigracion.push("borrar " + c + "/" + id); return storeSinEspia.remove(c, id); } };
        origenDatos = ORIGEN_CLAUDE_DB;
        await migrarDatosGuardados();
    })()''')
    escrituras = await nav.evaluar('escriturasMigracion')
    viejo = await nav.evaluar('store.get("ingresos", "viejo-6a")')
    comprobar('Base compartida: migrarDatosGuardados no convierte nada', viejo.get('importe') == 5 and 'importeCentimos' not in viejo, str(viejo))
    comprobar('Base compartida: solo escribe la versión en Ajustes', escrituras == [f'ajustes/general'], str(escrituras))
    comprobar('Base compartida: la versión queda al día', await nav.evaluar('leerAjustes().then(a => a.versionDatos === VERSION_COPIA)'))
    # Control: en el navegador, con los mismos datos, sí convierte (la prueba de arriba detecta el cambio)
    await nav.evaluar('''(async () => {
        await guardarAjuste({ versionDatos: 1 });
        escriturasMigracion = [];
        origenDatos = ORIGEN_NAVEGADOR;
        await migrarDatosGuardados();
    })()''')
    comprobar('Control: en el navegador sí convierte', await nav.evaluar('store.get("ingresos", "viejo-6a").then(i => i.importeCentimos)') == 500
              and await nav.evaluar('escriturasMigracion.length') > 1)
    await nav.evaluar('store = storeSinEspia; store.remove("ingresos", "viejo-6a")')
    await nav.esperar(500)


async def probar_foco_sin_desplazar(nav):
    """(3) restaurarFoco con { desplazar: false } devuelve el foco sin mover la página."""
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(800)
    preparar = '''(() => {
        const contenido = document.querySelector("#contenido");
        const elemento = [...contenido.querySelectorAll("[data-clave-foco]")].find(e => e.offsetParent);
        elemento.focus();
        window.recuerdoFoco = recordarFoco(contenido);
        document.activeElement.blur();
        window.scrollTo(0, document.documentElement.scrollHeight);
        return window.scrollY;
    })()'''
    abajo = await nav.evaluar(preparar)
    comprobar('Foco sin desplazar: la página de Hoy es más alta que la ventana', abajo > 0, str(abajo))
    await nav.evaluar('restaurarFoco(document.querySelector("#contenido"), recuerdoFoco, { desplazar: false })')
    await nav.esperar(200)
    despues = await nav.evaluar('window.scrollY')
    comprobar('Foco sin desplazar: el foco vuelve y la página no se mueve',
              despues == abajo and await nav.evaluar('document.activeElement.dataset.claveFoco === recuerdoFoco.clave'), f'{abajo} → {despues}')
    # Control: sin la opción (lo de antes), la página sí salta hasta el elemento
    abajo = await nav.evaluar(preparar)
    await nav.evaluar('restaurarFoco(document.querySelector("#contenido"), recuerdoFoco)')
    await nav.esperar(200)
    con_salto = await nav.evaluar('window.scrollY')
    comprobar('Control: sin { desplazar: false } la página salta', con_salto < abajo, f'{abajo} → {con_salto}')
    await nav.evaluar('window.scrollTo(0, 0)')


async def probar_repintado_sin_salto(nav):
    """I-02 de punta a punta: el foco está arriba, se baja con la rueda y llega un cambio desde otro dispositivo."""
    await nav.evaluar('location.hash = "#hoy/proximas"')
    await nav.esperar(800)
    if await nav.evaluar('document.querySelector("#cajon").hidden'):
        await nav.pulsar('#pestana-cajon', 300)
    # Una tarea pendiente propia, para que el cajón tenga seguro una casilla (la lista, sin filtros: «Todas»)
    tarea_id = await nav.evaluar('crearTarea({ titulo: "Tarea para I-02", categoria: "otra" }).then(t => t.id)')
    await nav.evaluar('document.querySelector("#filtros-pendientes .boton-filtro").click()')
    await nav.esperar(500)
    variantes = [('arriba en la página', '[...document.querySelectorAll("#contenido [data-clave-foco]")].find(e => e.offsetParent)'),
                 ('en el cajón', 'document.querySelector("#cajon [data-lista] input")')]
    for numero, (donde, elemento) in enumerate(variantes):
        await nav.evaluar(f'{elemento}.focus(); window.scrollTo(0, document.documentElement.scrollHeight)')
        await nav.esperar(200)
        antes = await nav.evaluar('window.scrollY')
        await nav.evaluar(f'store.set("bandeja", "movil-i02-{numero}", {{ id: "movil-i02-{numero}", texto: "Desde el móvil", creada: obtenerHoy(), origen: "movil" }})')
        await nav.esperar(800)
        despues = await nav.evaluar('window.scrollY')
        comprobar(f'Repintado por un cambio de datos con el foco {donde}: la página no salta (I-02)',
                  antes > 0 and despues == antes and await nav.se_ve('[data-nota-id="movil-i02-%d"]' % numero), f'{antes} → {despues}')
    await nav.evaluar(f'Promise.all([0, 1].map(n => store.remove("bandeja", "movil-i02-" + n)).concat(store.remove("tasks", "{tarea_id}"))).then(() => window.scrollTo(0, 0))')
    await nav.esperar(500)
    await cerrar_cajon_si_abierto(nav)

async def probar_aviso_resultado_sincronizar(nav, url=URL_PANEL, fecha_simulada=None):
    """Revisión de la versión 16, parte 2: el aviso con el resultado de «Sincronizar ahora» tiene una × (44 px, con
    teclado), dura según lo largo que sea y como mínimo el doble que antes, no se cierra con el ratón o el foco encima y,
    con fallos o avisos naranja, espera a la ×. Conectores simulados, datos inventados."""
    base, conector_excel = await leer_simulados_6b(nav)
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [base, conector_excel, js_conector_google()]
        A, conexion, contexto = await abrir_pestana_canvas(navegador_cdp, url, guiones)
        try:
            ev = lambda expresion: evaluar_o_nada(A, expresion)
            visible = lambda: ev('!document.querySelector("#notificacion").hidden')
            await ev('guardarAjuste({ nombreExcel: "Espacio de prueba 2026" })')

            # 1) Todo bien: se cierra solo, pero tarda lo que haga falta para leerlo (y como mínimo el doble que antes)
            aviso = await pulsar_sincronizar_ahora(A)
            cerrar = await ev('''(b => b ? { alto: b.getBoundingClientRect().height, ancho: b.getBoundingClientRect().width, nombre: b.getAttribute("aria-label"),
                tab: b.tabIndex, visible: b.offsetParent !== null } : null)(document.querySelector("#notificacion-cerrar"))''') or {}
            comprobar('Aviso del resultado: lleva una × «Cerrar aviso» de 44 px que se alcanza con el teclado, y el texto es role="status"',
                      cerrar.get('alto', 0) >= 44 and cerrar.get('ancho', 0) >= 44 and cerrar.get('nombre') == 'Cerrar aviso' and cerrar.get('tab') == 0
                      and cerrar.get('visible') and await ev('document.querySelector("#notificacion-texto").getAttribute("role")') == 'status', str(cerrar))
            duracion = await ev(f'duracionNotificacion(false, {json.dumps(aviso)})')
            comprobar('Aviso del resultado: dura según lo largo que es y como mínimo el doble que un aviso normal',
                      (duracion or 0) >= max(2 * 5000, len(aviso) * 70) and await ev('duracionNotificacion(false, "Corto")') == 10000
                      and await ev('duracionNotificacion(false)') == 5000, f'{duracion} ms para {len(aviso)} caracteres')
            await A.esperar(6500)
            comprobar('Aviso del resultado: sin fallos se cierra solo, pero a los 6,5 s sigue a la vista (antes se iba a los 5 s)',
                      await ev('notificacionSeCierraSola()') is True and await visible(), aviso[:200])
            comprobar('Aviso del resultado: el texto es el mismo resumen (lo completo está en Estado de las fuentes)',
                      aviso.startswith('Excel:') and 'Canvas: ' in aviso)

            # 2) Con el ratón o el foco encima no se cierra; la × lo cierra y el foco no se pierde
            # (Chrome no deja emular «hover» por CDP y sin ventana dice «hover: none»: matchMedia se simula con un ratón de verdad)
            await ev('''window.__matchMediaReal = window.matchMedia.bind(window);
                window.__hoverSimulado = true;
                window.matchMedia = consulta => consulta === "(hover: hover)" ? { matches: window.__hoverSimulado } : window.__matchMediaReal(consulta); 0''')
            await ev('mostrarNotificacion("Aviso inventado de prueba"); document.querySelector("#notificacion").dispatchEvent(new MouseEvent("mouseenter")); 0')
            await A.esperar(5800)
            con_raton = await visible()
            await ev('document.querySelector("#notificacion").dispatchEvent(new MouseEvent("mouseleave")); mostrarNotificacion("Aviso inventado de prueba"); document.querySelector("#notificacion-cerrar").focus(); 0')
            await A.esperar(5800)
            con_foco = await visible()
            comprobar('Aviso: no se cierra solo mientras el ratón o el foco están encima', con_raton is True and con_foco is True, f'{con_raton} {con_foco}')
            await ev('window.matchMedia = window.__matchMediaReal; 0')
            await ev('document.querySelector("#notificacion-cerrar").click(); 0')
            await A.esperar(200)
            comprobar('Aviso: la × lo cierra y el foco pasa al contenido de la página',
                      not await visible() and await ev('document.activeElement.id') == 'contenido', await ev('document.activeElement.id'))

            # 2b) Sin hover (móvil): tras un toque el ratón «se queda encima» y el aviso debe cerrarse igual; el foco sigue pausando
            await ev('window.__hoverSimulado = false; 0')
            await ev('mostrarNotificacion("Aviso inventado de prueba"); document.querySelector("#notificacion").dispatchEvent(new MouseEvent("mouseenter")); 0')
            await A.esperar(5800)
            sin_hover = await visible()
            await ev('mostrarNotificacion("Aviso inventado de prueba"); document.querySelector("#notificacion-cerrar").focus(); 0')
            await A.esperar(5800)
            sin_hover_con_foco = await visible()
            await ev('window.matchMedia = window.__matchMediaReal; 0')
            await ev('document.querySelector("#notificacion-cerrar").click(); 0')
            comprobar('Aviso sin hover (móvil): el «ratón encima» no lo retiene y se cierra solo; con el foco dentro sigue sin cerrarse',
                      sin_hover is False and sin_hover_con_foco is True, f'{sin_hover} {sin_hover_con_foco}')

            # 3) Con un fallo: no se cierra solo, borde naranja, hasta la ×
            await ev('window.__google.fallo = "needs_reauth"; 0')
            aviso = await pulsar_sincronizar_ahora(A)
            comprobar('Aviso del resultado: con un fallo (Canvas) no se cierra solo y va con borde naranja, hasta cerrarlo con la ×',
                      await ev('notificacionSeCierraSola()') is False and await ev('document.querySelector("#notificacion").classList.contains("notificacion-atencion")')
                      and 'Canvas: Hay que volver a conectar' in aviso, aviso[:200])
            await ev('document.querySelector("#notificacion-cerrar").click(); 0')
            comprobar('Aviso del resultado: con la × se cierra también el que esperaba', not await visible())
            errores = [e for e in errores_canvas(A) if 'No se ha podido' not in str(e)]
            comprobar('Aviso del resultado: sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await conexion.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)
BOTONES_DE_LECTURA = ['#boton-sincronizar', '[data-accion="leer-canvas"]', '[data-accion="pegar-excel"]', '[data-accion="csv-excel"]', '[data-accion="subir-ics"]']


async def probar_barra_sincronizacion(nav, url=URL_PANEL, fecha_simulada=None):
    # Cálculo (sin pantalla): porciones según lo que suele tardar cada fase y avance dentro de cada una
    ev_nav = lambda expresion: evaluar_o_nada(nav, expresion)
    tres = '["agenda", "canvas", "calendario"]'
    reparto = await ev_nav(f'repartirBarraEntreFases({tres}, {{}}).map(p => [p.fase, Math.round(p.inicio * 100) / 100, Math.round(p.tamano * 100) / 100, p.esperado])')
    comprobar('Barra: sin medidas, cada fase usa su tiempo por defecto (Agenda 8 s, prácticas 10 s, Canvas 6 s, carpetas 12 s, calendario 8 s) y su porción es proporcional',
              reparto == [['agenda', 0, 36.36, 8000], ['canvas', 36.36, 27.27, 6000], ['calendario', 63.64, 36.36, 8000]]
              and await ev_nav('Object.entries(DURACION_POR_DEFECTO_FASES).map(([f, ms]) => f + ms).join()') == 'agenda8000,practicas10000,canvas6000,carpetas12000,calendario8000', str(reparto))
    medianas = await ev_nav('[duracionEsperadaDeFase("agenda", { agenda: [9000, 1000, 3000, 2000, 4000] }), duracionEsperadaDeFase("agenda", { agenda: [1000, 3000] }), duracionEsperadaDeFase("canvas", { agenda: [1] })]')
    comprobar('Barra: lo que suele tardar una fase es la mediana de sus medidas (impar, par) y sin medidas, su valor por defecto', medianas == [3000, 2000, 6000], str(medianas))
    avance = lambda indice, ms, terminada=False: ev_nav(f'calcularAvanceSincronizacion({{ reparto: repartirBarraEntreFases({tres}, {{}}), indice: {indice}, msEnFase: {ms}, terminada: {str(terminada).lower()} }})')
    lenta = [await avance(1, ms) for ms in (0, 3000, 6000, 12000, 60000, 10**7)]
    comprobar('Barra: dentro de una fase sube rápido al principio y cada vez más despacio, sin llegar nunca al final de su porción (Canvas: 36 → 62, nunca 63)',
              lenta == [36, 52, 58, 61, 62, 62], str(lenta))
    rapida = [await avance(0, 500), await avance(0, 500, True)]
    comprobar('Barra: una fase rápida que termina salta al final de su porción (Agenda: 36)', rapida[1] == 36 and rapida[0] < rapida[1], str(rapida))
    ultima = [await avance(2, 8000), await avance(2, 16000), await avance(2, 80000), await avance(2, 0, True)]
    comprobar('Barra: la última fase al doble de lo medido va por el 97 % y nunca llega al 100 % antes de terminar; a su tiempo, el salto final es pequeño (de 93 a 100)',
              ultima == [93, 97, 98, 100], str(ultima))

    base, conector_excel = await leer_simulados_6b(nav)
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [base, conector_excel, js_conector_google()]
        A, conexion, contexto = await abrir_pestana_canvas(navegador_cdp, url, guiones)
        try:
            barra = lambda: evaluar_o_nada(A, JS_ESTADO_BARRA)
            ev = lambda expresion: evaluar_o_nada(A, expresion)   # Con el código anterior, una función que falta no para la batería
            await ev('guardarAjuste({ nombreExcel: "Espacio de prueba 2026" }).then(() => { location.hash = "#estudios/fuentes"; })')
            await A.esperar(600)
            await evaluar_o_nada(A, JS_RELOJ_SIMULADO_BARRA)
            # Medidas de este dispositivo: se empieza sin ninguna
            sin_medidas = 'localStorage.removeItem("panel-dispositivo:duraciones-fases"); duracionesEnMemoria = null; 0'
            await ev(sin_medidas)

            # Con reloj simulado y sin conectores: qué se mide y cómo se mueve la barra
            await ev('window.__t = 0; empezarBarraSincronizacion(["agenda", "canvas", "calendario"]); empezarFaseSincronizacion("agenda"); window.__t = 4000; actualizarBarraSincronizacion(); 0')
            a_mitad = (await barra() or {}).get('valor')
            await ev('terminarFaseSincronizacion("agenda", true); window.__t = 4100; empezarFaseSincronizacion("canvas"); window.__t = 9000; terminarFaseSincronizacion("canvas", false); '
                     'window.__t = 9500; empezarFaseSincronizacion("calendario"); window.__t = 9700; terminarFaseSincronizacion("calendario", true, { medir: false }); 0')
            despues_fases = (await barra() or {}).get('valor')
            await ev('empezarFaseSincronizacion("agenda"); 0')   # Una vuelta atrás (no debería pasar): la barra no baja
            no_baja = (await barra() or {}).get('valor')
            await ev('terminarBarraSincronizacion(); window.__despues.splice(0).forEach(f => f()); ocultarBarraSincronizacion(); 0')   # Canvas falló: se quedaría hasta «Cerrar»
            medidas = await ev('JSON.parse(localStorage.getItem("panel-dispositivo:duraciones-fases"))')
            comprobar('Barra: apunta en este dispositivo lo que tardó cada fase buena (Agenda 4 s), aunque otra falle; ni la fallida (Canvas) ni el calendario «ocupado» se miden',
                      medidas == {'agenda': [4000]}, str(medidas))
            comprobar('Barra: la Agenda a mitad (4 s de 8) va por su porción, al terminar todo llega al final, y nunca retrocede',
                      a_mitad == 21 and despues_fases == 100 and no_baja == 100, f'{a_mitad} {despues_fases} {no_baja}')
            await ev('for (const ms of [1000, 2000, 3000, 50, 999999]) apuntarDuracionDeFase("canvas", ms); 0')
            await ev('apuntarDuracionDeFase("canvas", 7000); 0')
            medidas = await ev('JSON.parse(localStorage.getItem("panel-dispositivo:duraciones-fases"))')
            comprobar('Barra: de cada fase se guardan solo las 5 últimas medidas, recortadas a 0,5 s – 2 min, y la porción usa su mediana',
                      (medidas or {}).get('canvas') == [2000, 3000, 500, 120000, 7000]
                      and await ev('duracionEsperadaDeFase("canvas", leerDuracionesDeFases())') == 3000, str(medidas))
            await ev('localStorage.setItem("panel-dispositivo:duraciones-fases", "{roto"); duracionesEnMemoria = null; 0')
            roto = await ev('(() => { try { apuntarDuracionDeFase("agenda", 2000); return leerDuracionesDeFases(); } catch (e) { return "error " + e.message; } })()')
            comprobar('Barra: con las medidas rotas en este navegador, empieza de cero sin errores', roto == {'agenda': [2000]}, str(roto))
            await ev(sin_medidas)
            # El reparto no va en la base compartida ni en la copia de seguridad
            comprobar('Barra: las medidas no están en el Store (ni en la copia de seguridad)',
                      'duraciones' not in json.dumps(await ev('leerTodasLasColecciones()') or {}))

            # Una lectura a mano (filas pegadas) no saca la barra
            await ev(f'leerYSincronizar(FUENTE_EXCEL, {{ texto: {json.dumps(fila_agenda("Matemáticas", "Fila inventada para la barra", "2026-12-01"))} }})')
            comprobar('Barra: las lecturas a mano no la sacan', await ev('!!document.querySelector("#barra-sincronizacion")?.hidden'))

            # Mientras lee: azul, con la fase, el avance de la Agenda ya leída y los botones de leer desactivados
            await ev('window.__google.pausa = new Promise(r => { window.__google.soltar = r; }); document.querySelector("#boton-sincronizar").click(); 0')
            await esperar_hasta(A, 'document.querySelector("#barra-sincronizacion-texto")?.textContent === "Leyendo Canvas…"', 8000)
            b = await barra() or {}
            # Tres fases desde la 6d (Agenda, Canvas y calendario): sin medidas, la porción de la Agenda es el 36 %
            comprobar('Barra: mientras lee sale abajo, azul, role="progressbar", con la fase («Leyendo Canvas…») y la Agenda ya contada (36 %, su porción)',
                      b.get('visible') and b.get('rol') == 'progressbar' and b.get('texto') == 'Leyendo Canvas…' and b.get('valor') == 36
                      and not b.get('fallo') and b.get('relleno') == b.get('azul'), str(b))
            await A.esperar(400)
            desactivados = await ev(f'{json.dumps(BOTONES_DE_LECTURA)}.map(s => document.querySelector(s)?.disabled === true)')
            comprobar('Barra: mientras lee, «Sincronizar ahora», «Leer Canvas ahora», «Pegar filas», «Elegir un .csv» y «Subir el .ics» están desactivados',
                      desactivados == [True] * len(BOTONES_DE_LECTURA), str(desactivados))
            valores = []
            for t in (3000, 6000, 12000, 60000):
                await ev(f'window.__t = lecturaEnCurso.inicioFase + {t}; actualizarBarraSincronizacion(); 0')
                valores.append((await barra() or {}).get('valor'))
            comprobar('Barra: Canvas lento (3 s, 6 s, 12 s, 60 s, de 6 s esperados) sube despacio sin llegar al final de su porción (63 %)',
                      valores == [52, 58, 61, 62], str(valores))
            # Doble pulsación: no vuelve a leer
            llamadas = await ev('window.__google.llamadas.length')
            await ev('document.querySelector("#boton-sincronizar").click(); sincronizarDesdeCabecera(); leerCanvasDesdeBoton(); 0')
            await A.esperar(400)
            comprobar('Barra: una segunda pulsación mientras lee no hace nada (no se lee dos veces)',
                      await ev('window.__google.llamadas.length') == llamadas, str(llamadas))

            # Fin correcto: llega al 100 % y desaparece; los botones vuelven
            await ev('document.querySelector("#notificacion-texto").textContent = ""; window.__google.pausa = null; window.__google.soltar(); 0')
            await esperar_hasta(A, 'document.querySelector("#notificacion-texto").textContent !== ""', 8000)
            b = await barra() or {}
            await ev('window.__despues.splice(0).forEach(f => f()); 0')
            await A.esperar(400)
            comprobar('Barra: al terminar bien llega al 100 % y después desaparece; los botones de leer vuelven a funcionar',
                      b.get('valor') == 100 and not b.get('fallo') and not (await barra() or {}).get('visible')
                      and await ev(f'{json.dumps(BOTONES_DE_LECTURA)}.every(s => document.querySelector(s)?.disabled === false)'), str(b))

            # Fin con error: todas las fases terminaron pero Canvas falló: llena, naranja, «Falló: Canvas» y «Cerrar»
            await ev('window.__google.fallo = "needs_reauth"; document.querySelector("#notificacion-texto").textContent = ""; document.querySelector("#boton-sincronizar").click(); 0')
            await esperar_hasta(A, 'document.querySelector("#notificacion-texto").textContent !== ""', 8000)
            await ev('window.__despues.splice(0).forEach(f => f()); 0')
            b = await barra() or {}
            aviso = await ev('document.querySelector("#notificacion-texto").textContent')
            # Con la sesión de Google caducada fallan Canvas y el calendario (el mismo conector)
            comprobar('Barra: si una fase falla pero todas terminan, queda llena (100 %), en naranja con icono, «Falló: Canvas, calendario» y «Cerrar» (44 px); el aviso trae el motivo entero',
                      b.get('visible') and b.get('fallo') and b.get('valor') == 100 and b.get('texto') == 'Falló: Canvas, calendario' and b.get('icono')
                      and b.get('relleno') == b.get('naranja') and b.get('cerrar', 0) >= 44 and 'Hay que volver a conectar Google Calendar' in aviso, str(b))
            await ev('document.querySelector("#barra-sincronizacion-cerrar").click(); 0')
            await A.esperar(300)
            comprobar('Barra: no se va sola; «Cerrar» la esconde y deja el foco en «Sincronizar ahora»',
                      not (await barra() or {}).get('visible') and await ev('document.activeElement?.id') == 'boton-sincronizar')

            # Con tus prácticas: tres fases; si fallan las prácticas, «Falló: prácticas»
            await ev('window.__google.fallo = null; guardarAjuste({ nombreAlumnoExcel: "Usuario Inventado" })')
            await ev('document.querySelector("#notificacion-texto").textContent = ""; document.querySelector("#boton-sincronizar").click(); 0')
            await esperar_hasta(A, 'document.querySelector("#notificacion-texto").textContent !== ""', 8000)
            b = await barra() or {}
            comprobar('Barra: con tu nombre en el Excel también lee tus prácticas; si fallan, «Falló: prácticas» (llena y en naranja)',
                      b.get('fallo') and b.get('valor') == 100 and b.get('texto') == 'Falló: prácticas', str(b))
            await ev('guardarAjuste({ nombreAlumnoExcel: null, avisoPracticas: null })')

            # Corte de verdad (un error no previsto al guardar la Agenda): se para donde iba, en naranja
            await ev(sin_medidas)
            await ev('window.__sincronizarFuenteReal = sincronizarFuente; sincronizarFuente = async () => { throw new Error("corte inventado"); }; '
                            'document.querySelector("#notificacion-texto").textContent = ""; document.querySelector("#boton-sincronizar").click(); 0')
            await esperar_hasta(A, 'document.querySelector("#notificacion-texto").textContent !== ""', 8000)
            await ev('sincronizarFuente = window.__sincronizarFuenteReal; window.__despues.splice(0).forEach(f => f()); 0')
            b = await barra() or {}
            comprobar('Barra: si la lectura se corta de verdad, se queda parada a medias (no en un falso 100 %), en naranja: «Falló: la Agenda»',
                      b.get('visible') and b.get('fallo') and b.get('valor') == 36 and b.get('texto') == 'Falló: la Agenda', str(b))

            # Móvil de 390 px con el texto al 150 %: cabe, encima de la barra inferior, sin scroll horizontal
            await A.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
            await ev('aplicarTamanoTexto(150); medirBarraSincronizacion(); 0')
            await A.esperar(600)
            movil = await evaluar_o_nada(A, f'''(c => {{ const r = c.getBoundingClientRect(), i = document.querySelector(".menu-principal").getBoundingClientRect(),
                    n = document.querySelector("#barra-sincronizacion-cerrar").getBoundingClientRect();
                return {{ dentro: r.left >= 0 && r.right <= {ANCHO_MOVIL}, encima: r.bottom <= i.top, sinScroll: document.documentElement.scrollWidth <= {ANCHO_MOVIL},
                         cerrar: n.height >= 44 && n.width >= 44 && n.right <= {ANCHO_MOVIL}, texto: document.querySelector("#barra-sincronizacion-texto").getBoundingClientRect().width > 0 }}; }})
                (document.querySelector("#barra-sincronizacion"))''')
            await ev('aplicarTamanoTexto(100); 0')
            await A.enviar('Emulation.clearDeviceMetricsOverride')
            comprobar('Barra: en móvil de 390 px con el texto al 150 % cabe, va encima de la barra inferior, «Cerrar» mide 44 px y no hay scroll horizontal',
                      bool(movil) and all(movil.values()), str(movil))

            # prefers-reduced-motion: sin animación
            duracion = lambda: evaluar_o_nada(A, 'getComputedStyle(document.querySelector("#barra-sincronizacion-relleno")).transitionDuration')
            normal = await duracion()
            await A.enviar('Emulation.setEmulatedMedia', features=[{'name': 'prefers-reduced-motion', 'value': 'reduce'}])
            reducido = await duracion()
            comprobar('Barra: con prefers-reduced-motion avanza sin animación', normal not in (None, '0s') and reducido == '0s', f'{normal} {reducido}')
            errores = [e for e in errores_canvas(A) if 'No se ha podido' not in str(e)]
            comprobar('Barra: sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await conexion.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


# ---------------------------------------------------------------------------
# Etapa 6d, parte 2: calendario «Panel de tareas» en Google Calendar. Todo inventado: ids, calendarios y títulos.
# ---------------------------------------------------------------------------

# Datos inventados alrededor de «hoy» (el que vea el panel, real o simulado): tareas y pasos que deben ir o no al
# calendario. Se arma en JavaScript para poder usar sumarDias con el hoy del panel.
JS_DATOS_CALENDARIO = '''(() => {
  const hoy = obtenerHoy();
  const dia = (n) => sumarDias(hoy, n);
  const tarea = (id, campos) => ({ id, titulo: `Asunto ${id}`, categoria: "estudios", origen: "mia", hecha: false, creada: hoy, ...campos });
  return {
    hoy,
    asignaturas: [{ id: "asig-inventada", nombre: "Asignatura Inventada", nombreCompleto: "Asignatura Inventada completa", aliasExcel: [], aliasCanvas: [] }],
    proyectos: [
      { id: "proy-curso", nombre: "Proyecto Inventado", estado: "en-curso" },
      { id: "proy-pausa", nombre: "Proyecto Parado", estado: "en-pausa" }
    ],
    tasks: [
      tarea("t-mia", { fecha: dia(3), asignatura: "asig-inventada" }),
      tarea("t-excel-sin-reconocer", { fecha: dia(4), origen: "excel", asignaturaEnFuente: "Nombre Raro del Excel" }),
      tarea("t-hogar", { fecha: dia(1), categoria: "hogar" }),
      tarea("t-canvas", { fecha: dia(2), origen: "canvas", asignatura: "asig-inventada" }),
      tarea("t-sin-fecha", {}),
      tarea("t-hecha", { fecha: dia(2), hecha: true, fechaHecha: hoy }),
      tarea("t-descartada", { fecha: dia(2), origen: "excel", descartada: true, descartadaEl: hoy }),
      tarea("t-atrasada", { fecha: dia(-10) }),
      tarea("t-atrasada-60", { fecha: dia(-60) }),
      tarea("t-atrasada-61", { fecha: dia(-61) }),
      tarea("t-lejos-365", { fecha: dia(365) }),
      tarea("t-lejos-366", { fecha: dia(366) }),
      tarea("t-ya-no-esta", { fecha: dia(5), origen: "excel", yaNoEstaEnFuente: true }),
      tarea("t-repetida", { fecha: dia(7), repetir: { cada: 1, unidad: "semanas" } }),
      tarea("t-copia-hecha", { fecha: dia(0), hecha: true, fechaHecha: hoy, serieId: "t-repetida" })
    ],
    pasos: [
      { id: "p-pendiente", proyectoId: "proy-curso", texto: "Paso inventado", orden: 1, hecho: false, fecha: dia(6), descartado: false },
      { id: "p-hecho", proyectoId: "proy-curso", texto: "Paso hecho", orden: 2, hecho: true, fecha: dia(6), fechaHecho: hoy, descartado: false },
      { id: "p-descartado", proyectoId: "proy-curso", texto: "Paso descartado", orden: 3, hecho: false, fecha: dia(6), descartado: true },
      { id: "p-sin-fecha", proyectoId: "proy-curso", texto: "Paso sin fecha", orden: 4, hecho: false, descartado: false },
      { id: "p-en-pausa", proyectoId: "proy-pausa", texto: "Paso parado", orden: 1, hecho: false, fecha: dia(6), descartado: false }
    ]
  };
})()'''

# Un evento de Google inventado (como llega de list_events) ya pasado por eventoDelPanel
JS_EVENTO_NUESTRO = '''(clave, titulo, fecha, eventoId, creado = "2026-11-01T10:00:00Z", diaCompleto = true) =>
  ({ eventoId, clave, titulo, fecha, diaCompleto, creado })'''


async def probar_calendario_logica(nav):
    """Etapa 6d, parte 2 (lógica pura): qué va al calendario «Panel de tareas» y qué hay que hacer para que esté.
    Calendario de destino, marca, día completo, tareas y pasos que entran o no, crear, actualizar, borrar, duplicados,
    eventos ajenos, tope de 40 y protección contra borrados masivos. Sin conector: las funciones son puras."""
    ev = lambda expresion: evaluar_o_nada(nav, expresion)

    # 1) Calendario de destino: solo el llamado exactamente «Panel de tareas», y nunca si hay dos
    tres = '[{ id: "id-principal@inventado", summary: "persona@inventado" }, { id: "id-canvas@inventado", summary: "Calendario (Canvas) Persona Inventada" }, { id: "id-panel@inventado", summary: "Panel de tareas" }]'
    r = await ev(f'elegirCalendarioDelPanel({tres})') or {}
    comprobar('Calendario: con tres calendarios elige solo «Panel de tareas», por su nombre exacto', r == {'id': 'id-panel@inventado'}, str(r))
    r = await ev('elegirCalendarioDelPanel([{ id: "a", summary: "Principal" }, { id: "b", summary: "panel de tareas" }, { id: "c", summary: "Panel de tareas 2" }])') or {}
    comprobar('Calendario: sin uno llamado exactamente «Panel de tareas», no hay destino y dice que lo crees',
              r.get('id') is None and r.get('motivo') == 'Crea un calendario llamado Panel de tareas en Google Calendar.', str(r))
    r = await ev('elegirCalendarioDelPanel([{ id: "a", summary: "Panel de tareas" }, { id: "b", summary: " Panel de tareas " }])') or {}
    comprobar('Calendario: con dos llamados «Panel de tareas» no elige ninguno y lo explica',
              r.get('id') is None and 'varios calendarios' in (r.get('motivo') or ''), str(r))

    # 2) Marca neutra y fechas de día completo (fin exclusivo, comprobado en el calendario real)
    r = await ev('''({ marca: marcaDeEvento("tarea", "abc-123"), ida: claveDeMarca(marcaDeEvento("paso", "p-9")),
        dentro: claveDeMarca("Texto añadido a mano\\npanel-tareas:tarea:abc-123 más texto"), ajena: claveDeMarca("Cumpleaños de alguien"),
        vacia: claveDeMarca(undefined), horas: horasDeDiaCompleto("2026-12-31") })''') or {}
    comprobar('Calendario: la marca es «panel-tareas:<tipo>:<id>» y se reconoce aunque haya más texto; sin ella, es ajeno',
              r.get('marca') == 'panel-tareas:tarea:abc-123' and r.get('ida') == 'paso:p-9' and r.get('dentro') == 'tarea:abc-123'
              and r.get('ajena') is None and r.get('vacia') is None, str(r))
    comprobar('Calendario: un día completo va de las 00:00 de su día a las 00:00 del siguiente (también al cambiar de año)',
              r.get('horas') == {'startTime': '2026-12-31T00:00:00', 'endTime': '2027-01-01T00:00:00'}, str(r.get('horas')))

    # 3) Qué debería haber: tareas y pasos pendientes con fecha, sin Canvas, de hoy − 60 a hoy + 365
    deseados = await ev(f'eventosDeseadosDelCalendario({JS_DATOS_CALENDARIO}, obtenerHoy())') or []
    por_clave = {d['clave']: d for d in deseados}
    esperadas = {'tarea:t-mia', 'tarea:t-excel-sin-reconocer', 'tarea:t-hogar', 'tarea:t-atrasada', 'tarea:t-atrasada-60',
                 'tarea:t-lejos-365', 'tarea:t-ya-no-esta', 'tarea:t-repetida', 'paso:p-pendiente'}
    comprobar('Calendario: van las pendientes con fecha (también atrasadas, «ya no está» y la repetida) y los pasos pendientes de proyectos En curso',
              set(por_clave) == esperadas, str(sorted(set(por_clave) ^ esperadas)))
    for clave, motivo in [('tarea:t-canvas', 'las de Canvas'), ('tarea:t-sin-fecha', 'las que no tienen fecha'),
                          ('tarea:t-hecha', 'las hechas'), ('tarea:t-copia-hecha', 'la copia «hecha» de una repetida'),
                          ('tarea:t-descartada', 'las descartadas'), ('tarea:t-atrasada-61', 'las vencidas hace más de 60 días'),
                          ('tarea:t-lejos-366', 'las de dentro de más de 365 días'), ('paso:p-hecho', 'los pasos hechos'),
                          ('paso:p-descartado', 'los pasos descartados'), ('paso:p-sin-fecha', 'los pasos sin fecha'),
                          ('paso:p-en-pausa', 'los pasos de proyectos que no están En curso')]:
        comprobar(f'Calendario: no van {motivo}', len(por_clave) > 0 and clave not in por_clave)
    titulos = {clave: d['titulo'] for clave, d in por_clave.items()}
    comprobar('Calendario: título «Asignatura: asunto», con el nombre del Excel si no se reconoció, solo el asunto sin asignatura, y «Proyecto: paso»',
              titulos.get('tarea:t-mia') == 'Asignatura Inventada: Asunto t-mia'
              and titulos.get('tarea:t-excel-sin-reconocer') == 'Nombre Raro del Excel: Asunto t-excel-sin-reconocer'
              and titulos.get('tarea:t-hogar') == 'Asunto t-hogar' and titulos.get('paso:p-pendiente') == 'Proyecto Inventado: Paso inventado', str(titulos))
    comprobar('Calendario: la descripción es solo la marca (ni título, ni asignatura, ni nada personal)',
              len(deseados) > 0 and all(d['descripcion'] == 'panel-tareas:' + d['clave'] for d in deseados), str([d['descripcion'] for d in deseados][:3]))

    # 4) Lo que hay: eventos de list_events (forma real: start.date en los de día completo)
    r = await ev('''[eventoDelPanel({ id: "e1", status: "confirmed", summary: "S", description: "panel-tareas:tarea:t1", start: { date: "2026-11-20" }, end: { date: "2026-11-21" }, created: "2026-11-06T09:03:00Z" }),
        eventoDelPanel({ id: "e2", status: "cancelled", summary: "S", description: "panel-tareas:tarea:t1", start: { date: "2026-11-20" } }),
        eventoDelPanel({ id: "e3", status: "confirmed", summary: "Ajeno", start: { dateTime: "2026-11-20T10:00:00+01:00" } })]''') or [None] * 3
    comprobar('Calendario: un evento de día completo se lee con su fecha y su clave; uno cancelado no cuenta',
              r[0] == {'eventoId': 'e1', 'clave': 'tarea:t1', 'titulo': 'S', 'fecha': '2026-11-20', 'diaCompleto': True, 'creado': '2026-11-06T09:03:00Z'}
              and r[1] is None, str(r[:2]))
    comprobar('Calendario: un evento con hora se lee con su día y sin clave si no lleva la marca',
              (r[2] or {}).get('fecha') == '2026-11-20' and (r[2] or {}).get('clave') is None and (r[2] or {}).get('diaCompleto') is False, str(r[2]))

    # 5) El plan: crear, nada, actualizar, borrar, duplicados y ajenos
    plan = lambda deseados_js, existentes_js, extra='': ev(f'''(() => {{ const ev = {JS_EVENTO_NUESTRO};
        const d = (clave, titulo, fecha) => ({{ clave, descripcion: "panel-tareas:" + clave, titulo, fecha }});
        return planificarCalendario({{ deseados: {deseados_js}, existentes: {existentes_js}, tareasLeidas: true, hoy: "2026-11-08"{extra} }}); }})()''')
    r = await plan('[d("tarea:a", "A", "2026-11-10")]', '[]') or {}
    comprobar('Calendario: una tarea nueva crea su evento, con la marca y la fecha',
              r.get('operaciones') == [{'accion': 'crear', 'clave': 'tarea:a', 'descripcion': 'panel-tareas:tarea:a', 'titulo': 'A', 'fecha': '2026-11-10'}], str(r))
    r = await plan('[d("tarea:a", "A", "2026-11-10")]', '[ev("tarea:a", "A", "2026-11-10", "e-a")]') or {}
    comprobar('Calendario: si el evento ya está igual, no se hace nada', r.get('operaciones') == [] and r.get('aviso') is None, str(r))
    r = await plan('[d("tarea:a", "A nuevo", "2026-11-10"), d("tarea:b", "B", "2026-11-12"), d("tarea:c", "C", "2026-11-13")]',
                   '[ev("tarea:a", "A", "2026-11-10", "e-a"), ev("tarea:b", "B", "2026-11-11", "e-b"), ev("tarea:c", "C", "2026-11-13", "e-c", "x", false)]') or {}
    comprobar('Calendario: cambia el título, cambia la fecha o le han puesto hora a mano = se actualiza el mismo evento',
              sorted((o['accion'], o['eventoId'], o['titulo'], o['fecha']) for o in r.get('operaciones', []))
              == [('actualizar', 'e-a', 'A nuevo', '2026-11-10'), ('actualizar', 'e-b', 'B', '2026-11-12'), ('actualizar', 'e-c', 'C', '2026-11-13')], str(r))
    # La tarea hecha, descartada o borrada ya no está en los deseados: su evento se borra
    deseados_js = f'eventosDeseadosDelCalendario({JS_DATOS_CALENDARIO}, "2026-11-08")'
    r = await ev(f'''(() => {{ const ev = {JS_EVENTO_NUESTRO}; const datos = {JS_DATOS_CALENDARIO};
        const deseados = eventosDeseadosDelCalendario(datos, datos.hoy);
        const existentes = deseados.map((d, i) => ev(d.clave, d.titulo, d.fecha, "e-" + i)).concat([
          ev("tarea:t-hecha", "Asunto t-hecha", datos.hoy, "e-hecha"), ev("tarea:t-descartada", "Asunto t-descartada", datos.hoy, "e-descartada"),
          ev("tarea:no-existe", "Borrada", datos.hoy, "e-borrada"), ev("tarea:t-canvas", "Asunto t-canvas", datos.hoy, "e-canvas"),
          ev("paso:p-hecho", "Paso hecho", datos.hoy, "e-paso-hecho"),
          {{ eventoId: "e-ajeno", clave: null, titulo: "Evento ajeno", fecha: datos.hoy, diaCompleto: true, creado: "" }}]);
        return planificarCalendario({{ deseados, existentes, tareasLeidas: true, hoy: datos.hoy }}); }})()''') or {}
    operaciones = r.get('operaciones', [])
    comprobar('Calendario: hecha, descartada, borrada, de Canvas o paso hecho = se borra su evento (y nada más)',
              sorted(o['eventoId'] for o in operaciones) == ['e-borrada', 'e-canvas', 'e-descartada', 'e-hecha', 'e-paso-hecho']
              and all(o['accion'] == 'borrar' for o in operaciones), str(operaciones))
    comprobar('Calendario: un evento sin marca en «Panel de tareas» no se toca nunca',
              len(operaciones) > 0 and all(o.get('eventoId') != 'e-ajeno' for o in operaciones), str(operaciones))
    r = await plan('[d("tarea:a", "A", "2026-11-10"), d("tarea:b", "B", "2026-11-10")]',
                   '''[ev("tarea:a", "A", "2026-11-10", "e-nuevo", "2026-11-06T10:00:01Z"), ev("tarea:a", "A", "2026-11-10", "e-viejo", "2026-11-06T10:00:00Z"),
                      ev("tarea:b", "B", "2026-11-10", "e-y", "2026-11-06T10:00:00Z"), ev("tarea:b", "B", "2026-11-10", "e-x", "2026-11-06T10:00:00Z")]''') or {}
    comprobar('Calendario: con dos eventos de la misma tarea se conserva el más antiguo (si empatan, el de id menor) y se borra el otro',
              sorted((o['accion'], o['eventoId']) for o in r.get('operaciones', [])) == [('borrar', 'e-nuevo'), ('borrar', 'e-y')], str(r))

    # 6) Protección: sin tareas confirmadas como leídas no se toca nada; con ellas, una lista vacía borra lo nuestro
    r = await ev(f'''(() => {{ const ev = {JS_EVENTO_NUESTRO}; return planificarCalendario({{ deseados: [{{ clave: "tarea:a", descripcion: "panel-tareas:tarea:a", titulo: "A", fecha: "2026-11-10" }}],
        existentes: [ev("tarea:z", "Z", "2026-11-10", "e-z")], tareasLeidas: false, hoy: "2026-11-08" }}); }})()''') or {}
    comprobar('Calendario: si las tareas no se han leído del todo, no se planifica nada (ni borrar ni crear) y se avisa',
              r.get('operaciones') == [] and r.get('aviso') == 'No se han tocado los eventos porque no se pudieron leer las tareas.', str(r))
    tres_nuestros = '[ev("tarea:a", "A", "2026-11-10", "e-a"), ev("tarea:b", "B", "2026-11-10", "e-b"), ev("paso:c", "C", "2026-11-10", "e-c")]'
    r = await plan('[]', tres_nuestros) or {}
    comprobar('Calendario: con las tareas leídas y nada pendiente, los 3 eventos nuestros se borran (el calendario se vacía solo)',
              sorted((o['accion'], o['eventoId']) for o in r.get('operaciones', [])) == [('borrar', 'e-a'), ('borrar', 'e-b'), ('borrar', 'e-c')]
              and r.get('aviso') is None, str(r))
    r = await ev(f'''(() => {{ const ev = {JS_EVENTO_NUESTRO}; return planificarCalendario({{ deseados: [], existentes: {tres_nuestros}, tareasLeidas: false, hoy: "2026-11-08" }}); }})()''') or {}
    comprobar('Calendario: con la lista vacía pero las tareas sin leer, no se borra ninguno y se avisa',
              r.get('operaciones') == [] and r.get('aviso') == 'No se han tocado los eventos porque no se pudieron leer las tareas.', str(r))
    r = await plan('[]', 'Array.from({ length: 25 }, (_, i) => ev("tarea:h" + i, "H", "2026-11-10", "e-h" + i))') or {}
    comprobar('Calendario: con la lista vacía y 25 eventos nuestros, los borrados se retienen y se avisa',
              r.get('operaciones') == [] and r.get('borradosRetenidos') == 25
              and r.get('aviso') == 'Se iban a borrar 25 eventos. Revisa antes de continuar.', str(r))
    r = await plan('[]', '[{ eventoId: "e-ajeno", clave: null, titulo: "Ajeno", fecha: "2026-11-10", diaCompleto: true, creado: "" }]') or {}
    comprobar('Calendario: con la lista vacía y solo eventos ajenos, no hay nada que hacer ni que avisar',
              r.get('operaciones') == [] and r.get('aviso') is None, str(r))

    # 7) Protección contra borrados masivos: más de 20 y más de la mitad de los nuestros se retienen
    lote = lambda borrar, quedan: plan(f'Array.from({{ length: {quedan} }}, (_, i) => d("tarea:q" + i, "Q", "2026-11-10"))',
                                       f'''Array.from({{ length: {quedan} }}, (_, i) => ev("tarea:q" + i, "Q", "2026-11-10", "e-q" + i))
                                           .concat(Array.from({{ length: {borrar} }}, (_, i) => ev("tarea:h" + i, "H", "2026-11-10", "e-h" + i)))''')
    r = await lote(30, 20) or {}   # 30 de 50: más de 20 y más de la mitad
    comprobar('Calendario: un lote de 30 hechas de 50 eventos no se borra y avisa «Se iban a borrar 30 eventos. Revisa antes de continuar.»',
              not any(o['accion'] == 'borrar' for o in r.get('operaciones', [])) and r.get('borradosRetenidos') == 30
              and r.get('aviso') == 'Se iban a borrar 30 eventos. Revisa antes de continuar.', str({k: r.get(k) for k in ('borradosRetenidos', 'aviso')}))
    r = await lote(25, 35) or {}   # 25 de 60: más de 20 pero no más de la mitad
    comprobar('Calendario: un lote grande de hechas (25 de 60) que no llega a la mitad sí se borra',
              sum(o['accion'] == 'borrar' for o in r.get('operaciones', [])) == 25 and r.get('aviso') is None and r.get('borradosRetenidos') == 0, str(r.get('aviso')))
    r = await lote(2, 0) or {}     # 2 de 2: todos, pero pocos
    comprobar('Calendario: borrar uno o dos eventos no se ve afectado aunque sean todos',
              sum(o['accion'] == 'borrar' for o in r.get('operaciones', [])) == 2 and r.get('aviso') is None, str(r))
    r = await lote(21, 20) or {}   # 21 de 41: justo por encima de los dos límites
    comprobar('Calendario: 21 de 41 (justo por encima de los dos límites) se retiene', r.get('borradosRetenidos') == 21, str(r.get('aviso')))
    r = await plan('[d("tarea:n", "Nueva", "2026-11-10")]',
                   'Array.from({ length: 30 }, (_, i) => ev("tarea:h" + i, "H", "2026-11-10", "e-h" + i))') or {}
    comprobar('Calendario: con los borrados retenidos se sigue creando y actualizando lo demás',
              [o['accion'] for o in r.get('operaciones', [])] == ['crear'] and r.get('borradosRetenidos') == 30, str(r.get('operaciones')))

    # 8) Tope de 40 escrituras (los borrados cuentan): primero borrados, luego de hoy en adelante y al final las atrasadas
    r = await plan('''Array.from({ length: 45 }, (_, i) => d("tarea:f" + i, "F", sumarDias("2026-11-08", 44 - i)))
                      .concat([d("tarea:atr-1", "Atr", "2026-11-07"), d("tarea:atr-30", "Atr", "2026-10-09")])''',
                   '[ev("tarea:borrar-1", "B", "2026-11-10", "e-b1"), ev("tarea:borrar-2", "B", "2026-11-10", "e-b2")]') or {}
    operaciones = r.get('operaciones', [])
    fechas_creadas = [o['fecha'] for o in operaciones if o['accion'] == 'crear']
    comprobar('Calendario: como mucho 40 escrituras por sincronización (los borrados cuentan) y el resto queda «por enviar»',
              len(operaciones) == 40 and r.get('porEnviar') == 9, f'{len(operaciones)} y {r.get("porEnviar")}')
    comprobar('Calendario: con el tope van primero los borrados y después de hoy en adelante, por fecha; las atrasadas, al final',
              [o['accion'] for o in operaciones[:2]] == ['borrar', 'borrar'] and fechas_creadas == sorted(fechas_creadas)
              and fechas_creadas[0] == '2026-11-08' and '2026-11-07' not in fechas_creadas, str(fechas_creadas[:3]))
    r = await plan('[d("tarea:atr-30", "Atr", "2026-10-09"), d("tarea:atr-1", "Atr", "2026-11-07"), d("tarea:hoy", "Hoy", "2026-11-08")]', '[]') or {}
    comprobar('Calendario: las atrasadas van después de las de hoy, de la más reciente a la más antigua',
              [o['clave'] for o in r.get('operaciones', [])] == ['tarea:hoy', 'tarea:atr-1', 'tarea:atr-30'], str(r.get('operaciones')))
    r = await ev('intervaloDeLecturaDelPanel("2026-11-08")') or {}
    comprobar('Calendario: se lee de hoy − 90 a hoy + 395 (lo que se envía más 30 días de margen)',
              r == {'desde': '2026-08-10T00:00:00', 'hasta': '2027-12-08T00:00:00'}, str(r))


CALENDARIO_PANEL_INVENTADO = 'panel-inventado@group.calendar.test'
CALENDARIO_CANVAS_INVENTADO = 'canvas-inventado@import.calendar.test'
CALENDARIO_PRINCIPAL_INVENTADO = 'persona@inventado.test'
CALENDARIOS_TRES = [
    {'id': CALENDARIO_PRINCIPAL_INVENTADO, 'summary': CALENDARIO_PRINCIPAL_INVENTADO, 'timeZone': 'Europe/Madrid'},
    {'id': CALENDARIO_CANVAS_INVENTADO, 'summary': 'Calendario (Canvas) Persona Inventada', 'timeZone': 'UTC'},
    {'id': CALENDARIO_PANEL_INVENTADO, 'summary': 'Panel de tareas', 'timeZone': 'Europe/Madrid'}]
HERRAMIENTAS_ESCRITURA = ('create_event', 'update_event', 'delete_event')


def js_conector_calendario_panel(calendarios=None):
    """Conector de Google Calendar simulado con tres calendarios (principal, Canvas y «Panel de tareas») y escritura.
    Los eventos viven en el localStorage (los comparten las pestañas del mismo contexto: los dos «dispositivos»).
    Imita lo comprobado en el calendario real: sin eventos, list_events no trae «events»; delete devuelve
    { id, status: "cancelled" }. Toda escritura fuera de «Panel de tareas» (o sin calendarId, que en el real va al
    principal) se apunta en window.__calendario.violaciones: la prueba falla si hay alguna.
    A voluntad: window.__calendario.fallo = { herramienta, code } (falla esa herramienta), perderRespuestaEnCrear = n
    (el create número n de esta pestaña crea el evento y después falla, como una respuesta perdida) y pausaListar
    (promesa: list_events espera a que se suelte; con pausaSoloEn = id, solo en ese calendario)."""
    return f'''
(() => {{
  const CLAVE = '__calendarioSimulado';
  const PANEL = {json.dumps(CALENDARIO_PANEL_INVENTADO)};
  const PRINCIPAL = {json.dumps(CALENDARIO_PRINCIPAL_INVENTADO)};
  if (!localStorage.getItem(CLAVE)) {{
    localStorage.setItem(CLAVE, JSON.stringify({{ calendarios: {json.dumps(calendarios or CALENDARIOS_TRES, ensure_ascii=False)},
      eventos: {{
        [PANEL]: [{{ id: 'ajeno-1', summary: 'Evento ajeno inventado', start: {{ date: '2026-11-15' }}, end: {{ date: '2026-11-16' }}, status: 'confirmed', created: '2026-01-01T00:00:00Z' }}],
        {json.dumps(CALENDARIO_CANVAS_INVENTADO)}: [{{ id: 'canvas-1', summary: 'Entrega inventada [Curso]', start: {{ dateTime: '2026-11-10T22:55:00Z' }}, status: 'confirmed' }}],
        [PRINCIPAL]: [{{ id: 'principal-1', summary: 'Cita inventada', start: {{ dateTime: '2026-11-11T10:00:00+01:00' }}, status: 'confirmed' }}]
      }}, siguiente: 1 }}));
  }}
  const leer = () => JSON.parse(localStorage.getItem(CLAVE));
  const guardar = (estado) => localStorage.setItem(CLAVE, JSON.stringify(estado));
  window.__calendario = {{ llamadas: [], violaciones: [], fallo: null, perderRespuestaEnCrear: 0, creates: 0, pausaListar: null,
    estado: leer, guardar }};
  const respuesta = (p) => ({{ content: [{{ type: 'text', text: JSON.stringify(p) }}], payload: p }});
  const error = (code, retryable = false) => {{ const e = new Error(code); e.code = code; e.retryable = retryable; e.retryAfterMs = 5; return e; }};
  const fechaDe = (inicio) => (inicio && (inicio.date || String(inicio.dateTime || '').slice(0, 10))) || '';
  const antes = window.claude.use;
  let otro = null;
  const mcp = {{ async callTool(servidor, herramienta, entrada) {{
    if (servidor !== 'Google Calendar' && otro) return otro.callTool(servidor, herramienta, entrada);
    const c = window.__calendario;
    c.llamadas.push({{ servidor, herramienta, entrada: JSON.parse(JSON.stringify(entrada || {{}})) }});
    if (c.fallo && c.fallo.herramienta === herramienta) throw error(c.fallo.code, Boolean(c.fallo.retryable));
    const estado = leer();
    const calendario = (entrada && entrada.calendarId) || PRINCIPAL;   // Como el real: sin calendarId, el principal
    if ({json.dumps(list(HERRAMIENTAS_ESCRITURA))}.includes(herramienta) && calendario !== PANEL) {{
      c.violaciones.push({{ herramienta, calendarId: (entrada && entrada.calendarId) || null }});
    }}
    const eventos = (estado.eventos[calendario] = estado.eventos[calendario] || []);
    if (herramienta === 'list_calendars') return respuesta({{ calendars: estado.calendarios }});
    if (herramienta === 'list_events') {{
      if (c.pausaListar && (!c.pausaSoloEn || c.pausaSoloEn === calendario)) await c.pausaListar;
      const desde = String(entrada.startTime || '').slice(0, 10), hasta = String(entrada.endTime || '').slice(0, 10);
      const dentro = eventos.filter((e) => fechaDe(e.start) >= desde && fechaDe(e.start) < hasta);
      const tamano = entrada.pageSize || 100, n = entrada.pageToken ? Number(entrada.pageToken) : 0;
      const pagina = dentro.slice(n * tamano, (n + 1) * tamano);
      return respuesta({{ accessRole: 'owner', summary: 'x', ...(pagina.length ? {{ events: pagina }} : {{}}),
        ...((n + 1) * tamano < dentro.length ? {{ nextPageToken: String(n + 1) }} : {{}}) }});
    }}
    if (herramienta === 'create_event') {{
      const numero = estado.siguiente++;
      const segundos = String(numero % 60).padStart(2, '0'), minutos = String(Math.floor(numero / 60) % 60).padStart(2, '0');
      const fin = String(entrada.endTime).slice(0, 10), inicio = String(entrada.startTime).slice(0, 10);
      const evento = {{ id: 'ev-' + numero, summary: entrada.summary, description: entrada.description, status: 'confirmed',
        start: entrada.allDay ? {{ date: inicio }} : {{ dateTime: entrada.startTime }}, end: entrada.allDay ? {{ date: fin }} : {{ dateTime: entrada.endTime }},
        created: `2026-11-06T10:${{minutos}}:${{segundos}}Z`, useDefaultReminders: entrada.useDefaultReminders, availability: entrada.availability }};
      eventos.push(evento);
      guardar(estado);
      c.creates++;
      if (c.perderRespuestaEnCrear && c.creates === c.perderRespuestaEnCrear) throw error('upstream_error', true);
      return respuesta(evento);
    }}
    const evento = eventos.find((e) => e.id === entrada.eventId);
    if (!evento) throw error('not_found');
    if (herramienta === 'update_event') {{
      if (entrada.summary !== undefined) evento.summary = entrada.summary;
      if (entrada.startTime) evento.start = entrada.allDay ? {{ date: entrada.startTime.slice(0, 10) }} : {{ dateTime: entrada.startTime }};
      if (entrada.endTime) evento.end = entrada.allDay ? {{ date: entrada.endTime.slice(0, 10) }} : {{ dateTime: entrada.endTime }};
      guardar(estado);
      return respuesta(evento);
    }}
    if (herramienta === 'delete_event') {{
      estado.eventos[calendario] = eventos.filter((e) => e.id !== entrada.eventId);
      guardar(estado);
      return respuesta({{ id: entrada.eventId, status: 'cancelled' }});
    }}
    throw new Error('herramienta no esperada: ' + herramienta);
  }} }};
  window.claude.use = async (n) => {{
    if (n !== 'mcp') return antes(n);
    otro = await antes(n);
    return mcp;
  }};
}})();
'''


# En la pestaña: eventos de cada calendario simulado, escrituras hechas y helpers de tareas
JS_AYUDAS_CALENDARIO = '''
window.__eventosDe = (id) => (window.__calendario.estado().eventos[id] || []);
window.__escrituras = () => window.__calendario.llamadas.filter((l) => ["create_event", "update_event", "delete_event"].includes(l.herramienta));
window.__porClave = () => { const m = {}; for (const e of window.__eventosDe("%s")) { const c = claveDeMarca(e.description); if (c) (m[c] = m[c] || []).push(e); } return m; };
window.__tarea = (id, campos) => store.set("tasks", id, { id, titulo: "Asunto " + id, categoria: "estudios", origen: "mia", hecha: false, creada: obtenerHoy(), ...campos });
0''' % CALENDARIO_PANEL_INVENTADO


async def probar_calendario_panel_conector(nav, url=URL_PANEL, fecha_simulada=None):
    """Etapa 6d, parte 2 (adaptador): escribir en «Panel de tareas» con el conector simulado de tres calendarios.
    Solo se escribe en ese calendario y con su calendarId; la única función de escritura rechaza lo demás sin llamar
    al conector; crear, actualizar, borrar; eventos ajenos intactos; calendario inexistente o repetido; fallo a mitad
    sin duplicar; tope; tareas sin leer; borrados masivos; dos dispositivos. Todo inventado."""
    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [JS_BASE_DOS_DISPOSITIVOS, js_conector_calendario_panel()]
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, guiones)
        conexion_b = None
        try:
            ev = lambda expresion, pestana=A: evaluar_o_nada(pestana, expresion)
            await ev('window.__latenciaMs = 1; window.__retrasoEventosMs = 5; 0')
            await ev(JS_AYUDAS_CALENDARIO)
            sincronizar = lambda pestana=A: ev('actualizarCalendarioDelPanel()', pestana)
            limpiar_llamadas = lambda: ev('window.__calendario.llamadas = []; 0')
            panel = lambda: ev(f'window.__eventosDe("{CALENDARIO_PANEL_INVENTADO}")')
            por_clave = lambda: ev('window.__porClave()')

            # 1) Primera sincronización: crea lo pendiente, solo en «Panel de tareas», y no toca nada más
            canvas_antes = await ev(f'window.__eventosDe("{CALENDARIO_CANVAS_INVENTADO}")')
            principal_antes = await ev(f'window.__eventosDe("{CALENDARIO_PRINCIPAL_INVENTADO}")')
            await ev('''(async () => { const d = (n) => sumarDias(obtenerHoy(), n);
                await __tarea("t1", { fecha: d(2), origen: "excel", asignaturaEnFuente: "Asignatura Falsa" });
                await __tarea("t2", { fecha: d(1), categoria: "hogar" });
                await __tarea("t3", { fecha: d(6), origen: "excel" });
                await __tarea("t-canvas", { fecha: d(3), origen: "canvas" });
                await __tarea("t-sin-fecha", {});
                await __tarea("t-hecha", { fecha: d(1), hecha: true, fechaHecha: obtenerHoy() });
                await __tarea("t-atrasada", { fecha: d(-5) });
                await __tarea("t-vieja", { fecha: d(-61) });
                await store.set("proyectos", "pr1", { id: "pr1", nombre: "Proyecto Falso", estado: "en-curso", enlaces: {}, creado: obtenerHoy(), ultimaActividad: obtenerHoy() });
                await store.set("pasos", "pa1", { id: "pa1", proyectoId: "pr1", texto: "Paso falso", orden: 1, hecho: false, fecha: d(4), descartado: false });
                return 0; })()''')
            await limpiar_llamadas()
            r = await sincronizar() or {}
            claves = await por_clave() or {}
            escrituras = await ev('window.__escrituras()') or []
            comprobar('Calendario (conector): la primera sincronización crea lo pendiente (2 próximas, 1 del Excel, la atrasada y el paso)',
                      r.get('ok') is True and r.get('creados') == 5 and sorted(claves) == ['paso:pa1', 'tarea:t-atrasada', 'tarea:t1', 'tarea:t2', 'tarea:t3'], f'{r} {sorted(claves)}')
            comprobar('Calendario (conector): no se envían Canvas, sin fecha, hechas ni atrasadas de más de 60 días',
                      len(claves) > 0 and not any(c in claves for c in ('tarea:t-canvas', 'tarea:t-sin-fecha', 'tarea:t-hecha', 'tarea:t-vieja')))
            comprobar('Calendario (conector): toda escritura lleva el calendarId de «Panel de tareas» y ninguna cae en otro calendario',
                      len(escrituras) == 5 and all(e['entrada'].get('calendarId') == CALENDARIO_PANEL_INVENTADO for e in escrituras)
                      and await ev('window.__calendario.violaciones') == [], str(escrituras[:1]))
            comprobar('Calendario (conector): los calendarios de Canvas y principal quedan exactamente igual',
                      await ev(f'window.__eventosDe("{CALENDARIO_CANVAS_INVENTADO}")') == canvas_antes
                      and await ev(f'window.__eventosDe("{CALENDARIO_PRINCIPAL_INVENTADO}")') == principal_antes and bool(canvas_antes) and len(claves) > 0)
            uno = (claves.get('tarea:t1') or [{}])[0]
            hoy = await ev('obtenerHoy()')
            dentro_de_2 = await ev('sumarDias(obtenerHoy(), 2)')
            comprobar('Calendario (conector): evento de día completo con título «Asignatura: asunto», solo la marca en la descripción y sin recordatorios',
                      uno.get('summary') == 'Asignatura Falsa: Asunto t1' and uno.get('description') == 'panel-tareas:tarea:t1'
                      and uno.get('start') == {'date': dentro_de_2} and uno.get('end') == {'date': await ev('sumarDias(obtenerHoy(), 3)')}
                      and uno.get('useDefaultReminders') is False and uno.get('availability') == 'AVAILABILITY_FREE', json.dumps(uno, ensure_ascii=False))
            comprobar('Calendario (conector): el paso va como «Proyecto: paso»', (claves.get('paso:pa1') or [{}])[0].get('summary') == 'Proyecto Falso: Paso falso')
            ajeno = [e for e in await panel() or [] if e['id'] == 'ajeno-1']
            comprobar('Calendario (conector): el evento sin marca de «Panel de tareas» sigue intacto',
                      len(claves) > 0 and ajeno == [{'id': 'ajeno-1', 'summary': 'Evento ajeno inventado', 'start': {'date': '2026-11-15'}, 'end': {'date': '2026-11-16'}, 'status': 'confirmed', 'created': '2026-01-01T00:00:00Z'}], str(ajeno))
            herramientas = sorted({(l['servidor'], l['herramienta']) for l in await ev('window.__calendario.llamadas') or []})
            comprobar('Calendario (conector): solo usa list_calendars, list_events y create_event del servidor «Google Calendar»',
                      herramientas == [('Google Calendar', 'create_event'), ('Google Calendar', 'list_calendars'), ('Google Calendar', 'list_events')], str(herramientas))
            ajustes = await ev('leerAjustes()') or {}
            comprobar('Calendario (conector): apunta cuándo se actualizó, sin aviso, sin nada por enviar y sin «ocupado»',
                      bool(ajustes.get('calendarioPanelEl')) and not ajustes.get('avisoCalendarioPanel') and not ajustes.get('calendarioPanelPorEnviar')
                      and not ajustes.get('calendarioPanelOcupadoHasta'), str({k: v for k, v in ajustes.items() if 'alendarioPanel' in k}))

            # 2) Sin cambios: ninguna escritura
            await limpiar_llamadas()
            r = await sincronizar() or {}
            comprobar('Calendario (conector): sin cambios en el panel, la siguiente sincronización no escribe nada',
                      r.get('ok') is True and await ev('window.__escrituras().length') == 0, str(r))

            # 3) Cambiar título y fecha = actualizar el mismo evento
            id_t1 = uno.get('id')
            await ev('store.get("tasks", "t1").then((t) => store.set("tasks", "t1", { ...t, titulo: "Asunto nuevo", fecha: sumarDias(obtenerHoy(), 9) }))')
            await limpiar_llamadas()
            r = await sincronizar() or {}
            t1 = (await por_clave() or {}).get('tarea:t1') or []
            escrituras = await ev('window.__escrituras()') or []
            comprobar('Calendario (conector): cambiar título y fecha actualiza el mismo evento (update_event con allDay y las dos horas)',
                      r.get('actualizados') == 1 and len(t1) == 1 and t1[0]['id'] == id_t1 and t1[0]['summary'] == 'Asignatura Falsa: Asunto nuevo'
                      and t1[0]['start'] == {'date': await ev('sumarDias(obtenerHoy(), 9)')}
                      and [e['herramienta'] for e in escrituras] == ['update_event'] and escrituras[0]['entrada'].get('allDay') is True
                      and escrituras[0]['entrada'].get('endTime', '').startswith(await ev('sumarDias(obtenerHoy(), 10)')), json.dumps(escrituras, ensure_ascii=False)[:300])

            # 4) Lo tocado a mano en Google se sobrescribe
            await ev('''(() => { const e = window.__calendario.estado(); const ev = e.eventos["%s"].find((x) => x.description === "panel-tareas:tarea:t2");
                ev.summary = "Cambiado a mano"; ev.start = { dateTime: ev.start.date + "T10:00:00+01:00" }; window.__calendario.guardar(e); return 0; })()''' % CALENDARIO_PANEL_INVENTADO)
            r = await sincronizar() or {}
            t2 = ((await por_clave() or {}).get('tarea:t2') or [{}])[0]
            comprobar('Calendario (conector): un título o una hora cambiados a mano en Google vuelven a ser los del panel',
                      r.get('actualizados') == 1 and t2.get('summary') == 'Asunto t2' and 'date' in (t2.get('start') or {}), json.dumps(t2, ensure_ascii=False))

            # 5) Hecha, descartada y borrada = se borra su evento
            await ev('(async () => { await marcarTareaHecha("t2"); await descartarTarea("t3"); await borrarTareaPropia("t-atrasada"); return 0; })()')
            await limpiar_llamadas()
            r = await sincronizar() or {}
            claves = await por_clave() or {}
            comprobar('Calendario (conector): marcar hecha, descartar y borrar quitan sus eventos en la siguiente sincronización',
                      r.get('borrados') == 3 and sorted(claves) == ['paso:pa1', 'tarea:t1'], f'{r} {sorted(claves)}')
            comprobar('Calendario (conector): el evento ajeno sigue ahí después de borrar',
                      r.get('borrados') == 3 and any(e['id'] == 'ajeno-1' for e in await panel() or []))

            # 6) La única función de escritura rechaza, sin llamar al conector, lo que no sea «Panel de tareas»
            r = await ev(f'''(async () => {{
                const mcp = await window.claude.use("mcp");
                const escribir = crearEscritorDelCalendario(mcp, "{CALENDARIO_PANEL_INVENTADO}", ["ev-permitido"]);
                const antes = window.__calendario.llamadas.length;
                const prueba = async (herramienta, entrada) => {{ try {{ await escribir(herramienta, entrada); return "hecha"; }} catch (e) {{ return e.code; }} }};
                const resultados = {{
                  sinCalendario: await prueba("create_event", {{ summary: "x", startTime: "2026-11-20T00:00:00", endTime: "2026-11-21T00:00:00", allDay: true }}),
                  calendarioVacio: await prueba("create_event", {{ calendarId: "", summary: "x", startTime: "2026-11-20T00:00:00", endTime: "2026-11-21T00:00:00" }}),
                  canvas: await prueba("delete_event", {{ calendarId: "{CALENDARIO_CANVAS_INVENTADO}", eventId: "ev-permitido" }}),
                  principal: await prueba("create_event", {{ calendarId: "{CALENDARIO_PRINCIPAL_INVENTADO}", summary: "x", startTime: "2026-11-20T00:00:00", endTime: "2026-11-21T00:00:00" }}),
                  idNoListado: await prueba("update_event", {{ calendarId: "{CALENDARIO_PANEL_INVENTADO}", eventId: "ev-de-otra-sesion", summary: "x" }}),
                  ajeno: await prueba("delete_event", {{ calendarId: "{CALENDARIO_PANEL_INVENTADO}", eventId: "ajeno-1" }}),
                  otraHerramienta: await prueba("list_events", {{ calendarId: "{CALENDARIO_PANEL_INVENTADO}" }}),
                  sinDestino: await (async () => {{ try {{ await crearEscritorDelCalendario(mcp, "", [])("create_event", {{ calendarId: "", summary: "x" }}); return "hecha"; }} catch (e) {{ return e.code; }} }})()
                }};
                return {{ resultados, llamadas: window.__calendario.llamadas.length - antes }};
            }})()''') or {}
            comprobar('Calendario (conector): la función de escritura rechaza sin calendarId, con otro calendario, con un id no listado, un ajeno u otra herramienta',
                      set((r.get('resultados') or {}).values()) == {'escritura_rechazada'} and len(r.get('resultados') or {}) == 8, str(r.get('resultados')))
            comprobar('Calendario (conector): lo rechazado no llega al conector (ninguna llamada) ni a ningún calendario',
                      r.get('llamadas') == 0 and await ev('window.__calendario.violaciones') == [] and any(e['id'] == 'ajeno-1' for e in await panel() or []), str(r.get('llamadas')))

            # 7) Calendario inexistente y repetido: no se escribe nada y se avisa
            calendarios_buenos = await ev('window.__calendario.estado().calendarios')
            async def con_calendarios(lista):
                await ev(f'(() => {{ const e = window.__calendario.estado(); e.calendarios = {json.dumps(lista)}; window.__calendario.guardar(e); return 0; }})()')
            await ev('__tarea("t-nueva", { fecha: sumarDias(obtenerHoy(), 5) })')
            await con_calendarios([c for c in CALENDARIOS_TRES if c['summary'] != 'Panel de tareas'])
            await limpiar_llamadas()
            r = await sincronizar() or {}
            ajustes = await ev('leerAjustes()') or {}
            comprobar('Calendario (conector): sin calendario «Panel de tareas» no escribe nada y dice que lo crees (en Estado de las fuentes)',
                      r.get('ok') is False and r.get('motivo') == 'Crea un calendario llamado Panel de tareas en Google Calendar.'
                      and await ev('window.__escrituras().length') == 0 and ajustes.get('avisoCalendarioPanel') == r.get('motivo'), str(r))
            await con_calendarios(CALENDARIOS_TRES + [{'id': 'panel-dos@group.calendar.test', 'summary': 'Panel de tareas'}])
            await limpiar_llamadas()
            r = await sincronizar() or {}
            comprobar('Calendario (conector): con dos calendarios «Panel de tareas» no escribe nada y avisa',
                      r.get('ok') is False and 'varios calendarios' in (r.get('motivo') or '') and await ev('window.__escrituras().length') == 0
                      and await ev('window.__calendario.violaciones') == [], str(r))
            await con_calendarios(calendarios_buenos)

            # 8) Fallo a mitad: el segundo create llega a Google pero su respuesta se pierde; no se reintenta ni se duplica
            await ev('(async () => { for (const n of ["n1", "n2", "n3"]) await __tarea(n, { fecha: sumarDias(obtenerHoy(), 20) }); return 0; })()')
            await ev('window.__calendario.creates = 0; window.__calendario.perderRespuestaEnCrear = 2; 0')
            await limpiar_llamadas()
            r = await sincronizar() or {}
            creates = [e['entrada']['description'] for e in await ev('window.__escrituras()') or [] if e['herramienta'] == 'create_event']
            ajustes = await ev('leerAjustes()') or {}
            comprobar('Calendario (conector): si una escritura falla, para ahí, lo dice y no reintenta el create (aunque el error sea pasajero)',
                      r.get('ok') is False and r.get('creados') == 1 and len(creates) == 2 and len(set(creates)) == 2
                      and bool(ajustes.get('avisoCalendarioPanel')) and not ajustes.get('calendarioPanelOcupadoHasta'), f'{r} {creates}')
            await ev('window.__calendario.perderRespuestaEnCrear = 0; 0')
            r = await sincronizar() or {}
            claves = await por_clave() or {}
            comprobar('Calendario (conector): la siguiente sincronización reconoce por su marca el evento de la respuesta perdida y no lo duplica',
                      r.get('ok') is True and all(len(claves.get(f'tarea:{n}', [])) == 1 for n in ('t-nueva', 'n1', 'n2', 'n3'))
                      and not (await ev('leerAjustes()') or {}).get('avisoCalendarioPanel'), f'{r} {[(k, len(v)) for k, v in claves.items()]}')

            # 9) Errores del conector: sin permiso de escritura (falta republicar) y sesión caducada al leer
            await ev('__tarea("t-permiso", { fecha: sumarDias(obtenerHoy(), 8) })')
            await ev('window.__calendario.fallo = { herramienta: "create_event", code: "not_in_manifest" }; 0')
            r = await sincronizar() or {}
            comprobar('Calendario (conector): sin permiso para escribir, dice que hay que volver a publicar la página',
                      r.get('ok') is False and r.get('motivo') == 'Falta el permiso para escribir en Google Calendar: vuelve a publicar la página y acepta el permiso nuevo.', str(r))
            await ev('window.__calendario.fallo = { herramienta: "list_calendars", code: "needs_reauth" }; 0')
            r = await sincronizar() or {}
            comprobar('Calendario (conector): con la sesión caducada al leer, dice que hay que volver a conectar Google Calendar',
                      r.get('ok') is False and 'volver a conectar Google Calendar' in (r.get('motivo') or ''), str(r))
            await ev('window.__calendario.fallo = null; 0')

            # 10) Tareas sin confirmar (la base compartida no respondió y la página usa el navegador): no se toca nada
            await ev('origenDatos = ORIGEN_NAVEGADOR_SIN_BASE; 0')
            await limpiar_llamadas()
            r = await sincronizar() or {}
            llamadas = await ev('window.__calendario.llamadas.length')
            await ev('origenDatos = ORIGEN_CLAUDE_DB; 0')
            comprobar('Calendario (conector): con las tareas sin confirmar no llama al conector, no borra nada y lo avisa',
                      r.get('ok') is False and r.get('motivo') == 'No se han tocado los eventos porque no se pudieron leer las tareas.' and llamadas == 0, f'{r} {llamadas}')

            # 11) Tope de 40 escrituras: 45 tareas nuevas = 40 ahora y 5 en la siguiente
            await sincronizar()   # t-permiso
            await ev('(async () => { for (let i = 0; i < 45; i++) await __tarea("lote-" + i, { fecha: sumarDias(obtenerHoy(), 30 + (i % 10)) }); return 0; })()')
            await limpiar_llamadas()
            r = await sincronizar() or {}
            ajustes = await ev('leerAjustes()') or {}
            comprobar('Calendario (conector): con 45 tareas nuevas escribe 40 y deja 5 para la siguiente (apuntado en los ajustes)',
                      r.get('ok') is True and await ev('window.__escrituras().length') == 40 and r.get('porEnviar') == 5
                      and ajustes.get('calendarioPanelPorEnviar') == 5, f'{r} {ajustes.get("calendarioPanelPorEnviar")}')
            r = await sincronizar() or {}
            claves = await por_clave() or {}
            comprobar('Calendario (conector): la siguiente sincronización envía las 5 que faltaban y ya no queda nada',
                      r.get('creados') == 5 and r.get('porEnviar') == 0 and all(len(claves.get(f'tarea:lote-{i}', [])) == 1 for i in range(45))
                      and not (await ev('leerAjustes()') or {}).get('calendarioPanelPorEnviar'), str(r))

            # 12) Un lote de 45 hechas de golpe (más de 20 y más de la mitad): no se borra y se avisa
            await ev('(async () => { for (let i = 0; i < 45; i++) await store.get("tasks", "lote-" + i).then((t) => store.set("tasks", t.id, { ...t, hecha: true, fechaHecha: obtenerHoy() })); return 0; })()')
            await limpiar_llamadas()
            r = await sincronizar() or {}
            ajustes = await ev('leerAjustes()') or {}
            comprobar('Calendario (conector): 45 hechas de golpe no se borran del calendario y se avisa «Se iban a borrar 45 eventos»',
                      r.get('ok') is True and r.get('borradosRetenidos') == 45 and await ev('window.__escrituras().length') == 0
                      and ajustes.get('avisoCalendarioPanel') == 'Se iban a borrar 45 eventos. Revisa antes de continuar.', f'{r}')

            # 13) Un duplicado (dos dispositivos que crearon a la vez): se conserva el más antiguo
            await ev('''(() => { const e = window.__calendario.estado(); const lista = e.eventos["%s"];
                const original = lista.find((x) => x.description === "panel-tareas:tarea:t1");
                lista.push({ ...original, id: "ev-duplicado", created: "2026-11-06T23:59:59Z" }); window.__calendario.guardar(e); return 0; })()''' % CALENDARIO_PANEL_INVENTADO)
            # (Los 45 eventos retenidos de la prueba anterior se quitan a mano del calendario simulado, con sus tareas)
            await ev('(async () => { for (let i = 0; i < 45; i++) await store.remove("tasks", "lote-" + i); return 0; })()')
            await ev('''(() => { const e = window.__calendario.estado();
                e.eventos["%s"] = e.eventos["%s"].filter((x) => !String(x.description || "").includes(":lote-")); window.__calendario.guardar(e); return 0; })()''' % (CALENDARIO_PANEL_INVENTADO, CALENDARIO_PANEL_INVENTADO))
            r = await sincronizar() or {}
            t1 = (await por_clave() or {}).get('tarea:t1') or []
            comprobar('Calendario (conector): un evento duplicado de la misma tarea se borra y queda el más antiguo',
                      [e['id'] for e in t1] == [id_t1] and r.get('borrados') == 1, f'{[e["id"] for e in t1]} {r}')

            # 14) Dos dispositivos: mientras A escribe, B se salta el calendario; al final, un evento por tarea
            await ev('__tarea("t-dos", { fecha: sumarDias(obtenerHoy(), 12) })')
            pestana_b, conexion_b = await abrir_otra_pestana(navegador_cdp, contexto, url + '#hoy', guiones)
            await esperar_panel_listo(pestana_b, url)
            await ev('window.__latenciaMs = 1; window.__retrasoEventosMs = 5; 0', pestana_b)
            await ev(JS_AYUDAS_CALENDARIO, pestana_b)
            await ev('window.__calendario.pausaListar = new Promise((r) => { window.__soltarListar = r; }); window.__sincA = actualizarCalendarioDelPanel(); 0')
            await esperar_hasta(pestana_b, 'leerAjustes().then((a) => Boolean(a.calendarioPanelOcupadoHasta))', 5000)
            rb = await sincronizar(pestana_b) or {}
            await ev('window.__calendario.pausaListar = null; window.__soltarListar(); 0')
            ra = await ev('window.__sincA') or {}
            claves = await por_clave() or {}
            comprobar('Calendario (dos dispositivos): mientras uno escribe, el otro se salta el calendario sin llamar al conector',
                      rb.get('ocupado') is True and await ev('window.__calendario.llamadas.length', pestana_b) == 0 and ra.get('ok') is True, f'{rb} {ra}')
            comprobar('Calendario (dos dispositivos): al final, un solo evento por tarea y «ocupado» liberado',
                      all(len(v) == 1 for v in claves.values()) and len(claves.get('tarea:t-dos', [])) == 1
                      and not (await ev('leerAjustes()') or {}).get('calendarioPanelOcupadoHasta'), str([(k, len(v)) for k, v in claves.items()]))
            # B tiene que haber recibido de la base que A ya terminó (si no, se lo salta otra vez, y está bien que lo haga)
            await esperar_hasta(pestana_b, 'leerAjustes().then((a) => !a.calendarioPanelOcupadoHasta)', 5000)
            await ev('window.__calendario.llamadas = []; 0', pestana_b)
            rb = await sincronizar(pestana_b) or {}
            comprobar('Calendario (dos dispositivos): después, el otro dispositivo ve lo mismo y no escribe nada',
                      rb.get('ok') is True and await ev('window.__escrituras().length', pestana_b) == 0
                      and await ev('window.__calendario.violaciones') == [] and await ev('window.__calendario.violaciones', pestana_b) == [], str(rb))
            errores = [e for e in errores_canvas(A) if 'calendario' not in str(e).lower()]
            comprobar('Calendario (conector): sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await conexion_a.close()
            if conexion_b:
                await conexion_b.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


# Detecta si alguien usa window.confirm, alert o prompt (en un Artifact no se ven: confirm devuelve false sin avisar)
JS_VIGILAR_DIALOGOS_NAVEGADOR = '''window.__dialogosNavegador = [];
for (const nombre of ["confirm", "alert", "prompt"]) window[nombre] = (...a) => { window.__dialogosNavegador.push(nombre); return nombre === "confirm" ? false : null; };
0'''
JS_FILA_CALENDARIO = '''(f => f ? { texto: f.querySelector("#texto-estado-calendario")?.textContent || "",
    aviso: f.querySelector("#estado-calendario-fuentes")?.textContent || "",
    avisoNaranja: (e => !!e && getComputedStyle(e).color === (x => (x.style.color = "var(--naranja-texto)", getComputedStyle(document.body.appendChild(x)).color))(document.createElement("i")))(f.querySelector("#estado-calendario-fuentes")),
    avisoIcono: !!f.querySelector("#estado-calendario-fuentes svg"),
    porEnviar: f.querySelector("#calendario-por-enviar")?.textContent || "",
    boton: f.querySelector('[data-accion="borrar-calendario-de-todas-formas"]')?.textContent.trim() || "" } : null)(document.querySelector("#estado-calendario-panel"))'''


async def probar_calendario_interfaz(nav, url=URL_PANEL, fecha_simulada=None):
    """Etapa 6d, parte 3 (interfaz del calendario «Panel de tareas»): fase de la barra al final de «Sincronizar ahora»
    (bien y con fallo), el aviso «Calendario: N creados…» y «Faltan N cambios», la fila de Estado de las fuentes, calendario
    inexistente o repetido y sin permiso de escritura sin romper el resto, «Borrar de todas formas» (solo con borrados
    retenidos, con el diálogo de la página, Cancelar sin cambiar nada y permiso por lote), móvil, copia de seguridad y
    la fila fuera de claude.ai. Todo inventado."""
    # Fuera de claude.ai (la pestaña principal, sin capacidades): la fila dice que solo funciona con el conector
    hash_antes = await nav.evaluar('location.hash')
    await nav.evaluar('location.hash = "#estudios/fuentes"; 0')
    await nav.esperar(500)
    fuera = await evaluar_o_nada(nav, f'(async () => ({{ fila: {JS_FILA_CALENDARIO}, fases: await fuentes.estado().then(fasesDeLaSincronizacion) }}))()')
    await nav.evaluar(f'location.hash = {json.dumps(hash_antes or "#hoy")}; 0')
    fila = (fuera or {}).get('fila') or {}
    comprobar('Calendario (interfaz): fuera de claude.ai la fila dice que solo funciona con el conector de Google Calendar, sin botón',
              'Solo funciona dentro de claude.ai, con el conector de Google Calendar.' in fila.get('texto', '') and not fila.get('boton')
              and isinstance((fuera or {}).get('fases'), list) and 'calendario' not in fuera['fases'], str(fuera))

    version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json/version'))
    async with websockets.connect(version['webSocketDebuggerUrl'], max_size=50_000_000) as conexion_navegador:
        navegador_cdp = Navegador(conexion_navegador)
        guiones = ([guion_fecha_simulada(fecha_simulada)] if fecha_simulada else []) + [JS_BASE_DOS_DISPOSITIVOS, js_conector_calendario_panel()]
        A, conexion_a, contexto = await abrir_pestana_canvas(navegador_cdp, url, guiones)
        try:
            ev = lambda expresion: evaluar_o_nada(A, expresion)
            await ev('window.__latenciaMs = 1; window.__retrasoEventosMs = 5; location.hash = "#estudios/fuentes"; 0')
            await ev(JS_AYUDAS_CALENDARIO)
            await ev(JS_VIGILAR_DIALOGOS_NAVEGADOR)
            await A.esperar(400)
            fila = lambda: ev(JS_FILA_CALENDARIO)
            notificacion = lambda: ev('document.querySelector("#notificacion-texto").textContent')
            cerrar_barra = lambda: ev('document.querySelector("#barra-sincronizacion-cerrar")?.click(); 0')

            async def sincronizar_ahora():
                """Pulsa «Sincronizar ahora» y devuelve el aviso final y cómo quedó la barra."""
                await ev('document.querySelector("#notificacion-texto").textContent = ""; document.querySelector("#boton-sincronizar").click(); 0')
                await esperar_hasta(A, 'document.querySelector("#notificacion-texto").textContent !== ""', 15000)
                await A.esperar(700)
                return await notificacion() or '', await ev(JS_ESTADO_BARRA) or {}

            r = await fila() or {}
            comprobar('Calendario (interfaz): en claude.ai, sin actualizar nunca, la fila lo dice y no hay botón de borrar',
                      'Sin actualizar nunca' in r.get('texto', '') and not r.get('boton') and not r.get('aviso'), str(r))
            fases = await ev('fuentes.estado().then(fasesDeLaSincronizacion)') or []
            comprobar('Calendario (interfaz): «Sincronizar ahora» tiene la fase del calendario, la última', fases[-1:] == ['calendario'], str(fases))

            # 1) Bien: fase «Enviando al calendario…» al final y el aviso termina con «Calendario: N creados, …»
            await ev('(async () => { await __tarea("t1", { fecha: sumarDias(obtenerHoy(), 2) }); await __tarea("t2", { fecha: sumarDias(obtenerHoy(), 3) }); return 0; })()')
            await ev(f'window.__calendario.pausaSoloEn = "{CALENDARIO_PANEL_INVENTADO}"; window.__calendario.pausaListar = new Promise((r) => {{ window.__soltar = r; }}); '
                     'document.querySelector("#notificacion-texto").textContent = ""; document.querySelector("#boton-sincronizar").click(); 0')
            await esperar_hasta(A, 'document.querySelector("#barra-sincronizacion-texto")?.textContent === "Enviando al calendario…"', 10000)
            en_curso = await ev('({ texto: document.querySelector("#barra-sincronizacion-texto")?.textContent, sincronizar: document.querySelector("#boton-sincronizar").disabled })') or {}
            await ev('window.__calendario.pausaListar = null; window.__soltar(); 0')
            await esperar_hasta(A, 'document.querySelector("#notificacion-texto").textContent !== ""', 10000)
            await A.esperar(700)
            aviso, barra = await notificacion() or '', await ev(JS_ESTADO_BARRA) or {}
            comprobar('Calendario (interfaz): la barra enseña «Enviando al calendario…» mientras escribe, con «Sincronizar ahora» desactivado',
                      en_curso.get('texto') == 'Enviando al calendario…' and en_curso.get('sincronizar') is True, str(en_curso))
            comprobar('Calendario (interfaz): el aviso final termina con «Calendario: 2 creados, 0 actualizados, 0 borrados.» (tras Canvas)',
                      aviso.endswith('Calendario: 2 creados, 0 actualizados, 0 borrados.') and 'Canvas:' in aviso
                      and aviso.index('Canvas:') < aviso.index('Calendario:') and not barra.get('fallo'), f'{aviso} {barra}')
            r = await fila() or {}
            comprobar('Calendario (interfaz): la fila dice «Actualizado hoy a las HH:MM (hace …)» y no hay aviso',
                      re.match(r'Actualizado hoy a las \d\d:\d\d \(hace [^)]+\)\. ', r.get('texto', '')) is not None and not r.get('aviso'), str(r))

            # 2) Sin permiso de escritura: «Falló: calendario» en naranja, el resto de la sincronización bien
            await ev('__tarea("t3", { fecha: sumarDias(obtenerHoy(), 4) })')
            await ev('window.__calendario.fallo = { herramienta: "create_event", code: "not_in_manifest" }; 0')
            canvas_antes = await ev('leerAjustes().then((a) => a.ultimaSyncCanvas)')
            aviso, barra = await sincronizar_ahora()
            r = await fila() or {}
            comprobar('Calendario (interfaz): sin permiso de escritura, la barra queda llena y en naranja con «Falló: calendario»',
                      barra.get('fallo') and barra.get('valor') == 100 and barra.get('texto') == 'Falló: calendario' and barra.get('relleno') == barra.get('naranja'), str(barra))
            comprobar('Calendario (interfaz): el aviso dice claramente que hay que volver a publicar la página, y Canvas se ha leído igual',
                      'Calendario: Falta el permiso para escribir en Google Calendar: vuelve a publicar la página y acepta el permiso nuevo.' in aviso
                      and 'Canvas:' in aviso and await ev('leerAjustes().then((a) => a.ultimaSyncCanvas)') != canvas_antes, aviso)
            comprobar('Calendario (interfaz): el último fallo sale en la fila, en naranja y con icono («Calendario, último aviso: …»)',
                      r.get('aviso', '').startswith('Calendario, último aviso: Falta el permiso para escribir') and r.get('avisoNaranja') and r.get('avisoIcono'), str(r))
            plegada = await ev('document.querySelector(\'section[data-plegable="estado-fuentes"]\')?.dataset.avisoPlegada || ""') or ''
            comprobar('Calendario (interfaz): con Estado de las fuentes plegada, la cabecera avisa «Falló el calendario»', 'Falló el calendario' in plegada, plegada)
            await ev('window.__calendario.fallo = null; 0')
            await cerrar_barra()

            # 3) Calendario inexistente y repetido: se dice, «Falló: calendario», y lo demás se guarda
            calendarios_buenos = await ev('window.__calendario.estado().calendarios')
            async def con_calendarios(lista):
                await ev(f'(() => {{ const e = window.__calendario.estado(); e.calendarios = {json.dumps(lista)}; window.__calendario.guardar(e); return 0; }})()')
            await con_calendarios([c for c in CALENDARIOS_TRES if c['summary'] != 'Panel de tareas'])
            aviso, barra = await sincronizar_ahora()
            r = await fila() or {}
            comprobar('Calendario (interfaz): sin calendario «Panel de tareas», el aviso y la fila dicen «Crea un calendario llamado Panel de tareas en Google Calendar»',
                      'Calendario: Crea un calendario llamado Panel de tareas en Google Calendar.' in aviso and barra.get('texto') == 'Falló: calendario'
                      and 'Crea un calendario llamado Panel de tareas en Google Calendar.' in r.get('aviso', '') and 'Canvas:' in aviso, f'{aviso} {r}')
            await cerrar_barra()
            await con_calendarios(CALENDARIOS_TRES + [{'id': 'panel-dos@group.calendar.test', 'summary': 'Panel de tareas'}])
            aviso, barra = await sincronizar_ahora()
            comprobar('Calendario (interfaz): con dos calendarios «Panel de tareas», avisa del duplicado y no escribe nada',
                      'varios calendarios llamados Panel de tareas' in aviso and barra.get('texto') == 'Falló: calendario'
                      and await ev('window.__calendario.violaciones') == [], aviso)
            await cerrar_barra()
            await con_calendarios(calendarios_buenos)
            aviso, barra = await sincronizar_ahora()
            r = await fila() or {}
            comprobar('Calendario (interfaz): cuando vuelve a ir bien, el aviso naranja desaparece de la fila',
                      'Calendario: 1 creado, 0 actualizados, 0 borrados.' in aviso and not r.get('aviso') and not barra.get('fallo'), f'{aviso} {r}')

            # 4) Tope: «Faltan N cambios; se enviarán en la próxima sincronización.» en el aviso y en la fila
            await ev('(async () => { for (let i = 0; i < 46; i++) await __tarea("lote-" + i, { fecha: sumarDias(obtenerHoy(), 30 + (i % 9)) }); return 0; })()')
            aviso, barra = await sincronizar_ahora()
            r = await fila() or {}
            comprobar('Calendario (interfaz): con el tope, el aviso termina con «Faltan 6 cambios; se enviarán en la próxima sincronización.»',
                      aviso.endswith('Calendario: 40 creados, 0 actualizados, 0 borrados. Faltan 6 cambios; se enviarán en la próxima sincronización.'), aviso)
            comprobar('Calendario (interfaz): la fila también dice cuántos cambios faltan, y sin borrados retenidos no hay botón de borrar',
                      r.get('porEnviar') == 'Faltan 6 cambios; se enviarán en la próxima sincronización.' and not r.get('boton'), str(r))
            aviso, barra = await sincronizar_ahora()
            r = await fila() or {}
            comprobar('Calendario (interfaz): la siguiente sincronización envía los 6 y la fila ya no dice que falte nada',
                      aviso.endswith('Calendario: 6 creados, 0 actualizados, 0 borrados.') and not r.get('porEnviar'), f'{aviso} {r}')

            # 5) Borrados retenidos: aviso naranja y botón «Borrar de todas formas (46 eventos)»
            await ev('(async () => { for (let i = 0; i < 46; i++) await store.get("tasks", "lote-" + i).then((t) => store.set("tasks", t.id, { ...t, hecha: true, fechaHecha: obtenerHoy() })); return 0; })()')
            aviso, barra = await sincronizar_ahora()
            r = await fila() or {}
            comprobar('Calendario (interfaz): 46 hechas de golpe: el aviso y la fila dicen «Se iban a borrar 46 eventos. Revisa antes de continuar.»',
                      'Se iban a borrar 46 eventos. Revisa antes de continuar.' in aviso and 'Se iban a borrar 46 eventos' in r.get('aviso', '') and r.get('avisoNaranja'), f'{aviso} {r}')
            comprobar('Calendario (interfaz): con borrados retenidos sale el botón «Borrar de todas formas (46 eventos)»',
                      r.get('boton') == 'Borrar de todas formas (46 eventos)', str(r))
            eventos_antes = len(await ev(f'window.__eventosDe("{CALENDARIO_PANEL_INVENTADO}")') or [])

            # 6) «Cancelar» en el diálogo de la página: no cambia nada
            await ev('window.__calendario.llamadas = []; document.querySelector(\'[data-accion="borrar-calendario-de-todas-formas"]\').click(); 0')
            await esperar_hasta(A, 'document.querySelector("#dialogo").open', 5000)
            dialogo = await ev('({ abierto: document.querySelector("#dialogo").open, modal: document.querySelector("#dialogo").matches(":modal"), titulo: document.querySelector("#dialogo-titulo").textContent, '
                               'texto: document.querySelector("#dialogo-texto").textContent, botones: [...document.querySelectorAll("#dialogo-botones button")].map((b) => b.textContent), '
                               'foco: document.activeElement?.dataset.indice })') or {}
            comprobar('Calendario (interfaz): «Borrar de todas formas» abre el diálogo de la página (modal), con Cancelar enfocado, y no window.confirm',
                      dialogo.get('abierto') and dialogo.get('modal') and dialogo.get('titulo') == 'Borrar eventos del calendario'
                      and '46 eventos' in dialogo.get('texto', '') and dialogo.get('botones') == ['Cancelar', 'Borrar 46 eventos']
                      and dialogo.get('foco') == '-1' and await ev('window.__dialogosNavegador') == [], str(dialogo))
            await ev('document.querySelector(\'#dialogo-botones [data-indice="-1"]\')?.click(); 0')   # ?.: sin diálogo, FALLO y no se para la batería
            await A.esperar(500)
            ajustes = await ev('leerAjustes()') or {}
            comprobar('Calendario (interfaz): «Cancelar» no guarda ningún permiso, no llama al conector y no borra nada',
                      not await ev('document.querySelector("#dialogo").open') and not ajustes.get('calendarioPanelPermisoBorrar')
                      and await ev('window.__calendario.llamadas.length') == 0
                      and len(await ev(f'window.__eventosDe("{CALENDARIO_PANEL_INVENTADO}")') or []) == eventos_antes
                      and (await fila() or {}).get('boton') == 'Borrar de todas formas (46 eventos)', str({k: v for k, v in ajustes.items() if 'alendarioPanel' in k}))

            # 7) «Borrar 46 eventos»: guarda el permiso (eventos y fecha) y borra 40 (tope) ahora y 6 en la siguiente, sin volver a preguntar
            await ev('document.querySelector("#notificacion-texto").textContent = ""; document.querySelector(\'[data-accion="borrar-calendario-de-todas-formas"]\').click(); 0')
            await esperar_hasta(A, 'document.querySelector("#dialogo").open', 5000)
            await ev('document.querySelector(\'#dialogo-botones [data-indice="0"]\')?.click(); 0')   # ?.: sin diálogo, FALLO y no se para la batería
            await esperar_hasta(A, 'document.querySelector("#notificacion-texto").textContent !== ""', 15000)
            await A.esperar(700)
            aviso = await notificacion() or ''
            ajustes = await ev('leerAjustes()') or {}
            hoy = await ev('obtenerHoy()')
            comprobar('Calendario (interfaz): al aceptar, guarda el permiso con el número de eventos y la fecha y borra en ese momento (40, el tope)',
                      ajustes.get('calendarioPanelPermisoBorrar') == {'eventos': 46, 'fecha': hoy}
                      and aviso == 'Calendario: 0 creados, 0 actualizados, 40 borrados. Faltan 6 cambios; se enviarán en la próxima sincronización.', f'{aviso} {ajustes.get("calendarioPanelPermisoBorrar")}')
            comprobar('Calendario (interfaz): después de borrar, el botón desaparece y el foco va a la fila del calendario',
                      not (await fila() or {}).get('boton') and await ev('document.activeElement?.dataset.claveFoco') == 'estado-calendario-panel', str(await ev('document.activeElement?.outerHTML.slice(0, 80)')))
            aviso, barra = await sincronizar_ahora()
            ajustes = await ev('leerAjustes()') or {}
            claves = await ev('window.__porClave()') or {}
            comprobar('Calendario (interfaz): la siguiente sincronización borra los 6 que faltaban sin volver a preguntar y quita el permiso (ya usado)',
                      aviso.endswith('Calendario: 0 creados, 0 actualizados, 6 borrados.') and not await ev('document.querySelector("#dialogo").open')
                      and not ajustes.get('calendarioPanelPermisoBorrar') and not any(k.startswith('tarea:lote-') for k in claves), f'{aviso} {sorted(claves)[:5]}')

            # 8) Permiso por lote: uno para menos eventos, o de otro día, no sirve; el de hoy con esos eventos, sí
            await ev('(async () => { for (let i = 0; i < 30; i++) await __tarea("dos-" + i, { fecha: sumarDias(obtenerHoy(), 50) }); return 0; })()')
            await ev('actualizarCalendarioDelPanel()')
            await ev('(async () => { for (let i = 0; i < 30; i++) await store.get("tasks", "dos-" + i).then((t) => store.set("tasks", t.id, { ...t, hecha: true, fechaHecha: obtenerHoy() })); return 0; })()')
            permiso = lambda eventos, dias: ev(f'guardarAjuste({{ calendarioPanelPermisoBorrar: {{ eventos: {eventos}, fecha: sumarDias(obtenerHoy(), {dias}) }} }}).then(() => actualizarCalendarioDelPanel())')
            r_menos = await permiso(25, 0) or {}
            r_ayer = await permiso(30, -1) or {}
            r_bueno = await permiso(30, 0) or {}
            comprobar('Calendario (permiso por lote): un permiso para 25 no sirve para un lote de 30, ni uno de ayer para el de hoy',
                      r_menos.get('borradosRetenidos') == 30 and r_menos.get('borrados') == 0 and r_ayer.get('borradosRetenidos') == 30 and r_ayer.get('borrados') == 0, f'{r_menos} {r_ayer}')
            comprobar('Calendario (permiso por lote): el permiso de hoy para esos 30 los borra y después se quita',
                      r_bueno.get('borrados') == 30 and r_bueno.get('borradosRetenidos') == 0 and not (await ev('leerAjustes()') or {}).get('calendarioPanelPermisoBorrar'), str(r_bueno))

            # 9) Móvil de 390 px con el texto al 150 %: la fila con aviso, «faltan» y botón, sin scroll horizontal y con 44 px
            await ev('guardarAjuste({ avisoCalendarioPanel: "Se iban a borrar 46 eventos. Revisa antes de continuar.", calendarioPanelBorradosRetenidos: 46, calendarioPanelPorEnviar: 6 }).then(() => programarRepintado())')
            await A.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
            await ev('aplicarTamanoTexto(150); 0')
            await A.esperar(700)
            await ev('(t => t && t.classList.contains("tarjeta-plegada") && t.querySelector(".boton-plegar").click())(document.querySelector(\'section[data-plegable="estado-fuentes"]\')); 0')
            await A.esperar(400)
            # El panel sin atributos sigue al sistema: se pide el modo oscuro para comprobar ese juego (Moderno oscuro)
            await A.enviar('Emulation.setEmulatedMedia', features=[{'name': 'prefers-color-scheme', 'value': 'dark'}])
            await A.esperar(300)  # El modo Automático reacciona al cambio del sistema (9c)
            movil = await ev(f'''(f => {{ const botones = [...f.querySelectorAll("button")].filter(b => b.getClientRects().length);
                const fondo = getComputedStyle(document.body).backgroundColor;
                return {{ sinScroll: document.documentElement.scrollWidth <= {ANCHO_MOVIL}, dentro: f.getBoundingClientRect().right <= {ANCHO_MOVIL},
                         seVe: f.getClientRects().length > 0 && !!f.querySelector("#estado-calendario-fuentes") && !!f.querySelector("#calendario-por-enviar"),
                         botones: botones.length > 0 && botones.every(b => b.getBoundingClientRect().height >= 44 && b.getBoundingClientRect().width >= 44),
                         oscuro: fondo === "rgb(20, 23, 43)" }}; }})(document.querySelector("#estado-calendario-panel"))''')
            await A.enviar('Emulation.setEmulatedMedia', features=[])
            await ev('aplicarTamanoTexto(100); 0')
            await A.enviar('Emulation.clearDeviceMetricsOverride')
            comprobar('Calendario (interfaz): en móvil de 390 px con el texto al 150 %, la fila (aviso, «faltan» y botón) sin scroll horizontal, con 44 px y en tema oscuro',
                      bool(movil) and all(movil.values()), str(movil))

            # 10) Copia de seguridad: los campos del calendario viajan; una copia vieja (sin ellos) se importa igual
            await ev('guardarAjuste({ calendarioPanelEl: "2026-11-06T10:00:00.000Z", calendarioPanelPermisoBorrar: { eventos: 46, fecha: obtenerHoy() } })')
            ajustes_copia = await ev('leerTodasLasColecciones().then((c) => c.ajustes.find((d) => d.id === "general"))') or {}
            campos = ['calendarioPanelEl', 'avisoCalendarioPanel', 'calendarioPanelPorEnviar', 'calendarioPanelBorradosRetenidos', 'calendarioPanelPermisoBorrar']
            comprobar('Calendario (copia): los campos del calendario van en la copia de seguridad (y ninguna relación tarea → evento)',
                      all(c in ajustes_copia for c in campos) and 'mapaCalendar' not in ajustes_copia
                      and 'eventosCalendario' not in (await ev('leerTodasLasColecciones().then(Object.keys)') or ['eventosCalendario']), str(sorted(k for k in ajustes_copia if 'alendario' in k)))
            await ev('''(async () => { const vieja = { tasks: [{ id: "vieja-1", titulo: "Tarea de una copia vieja", categoria: "hogar", origen: "mia", hecha: false, creada: "2026-11-01", fecha: sumarDias(obtenerHoy(), 5) }],
                ajustes: [{ id: "general", versionDatos: 3, ultimaCopia: "2026-11-01" }] };
                await sustituirDatos(convertirColeccionesAVersionActual(vieja, 3)); return 0; })()''')
            ajustes = await ev('leerAjustes()') or {}
            r = await ev('actualizarCalendarioDelPanel()') or {}
            claves = await ev('window.__porClave()') or {}
            comprobar('Calendario (copia): una copia vieja, sin esos campos, se importa igual y el calendario sigue funcionando después',
                      not any(c in ajustes for c in campos) and ajustes.get('ultimaCopia') == '2026-11-01' and r.get('ok') is True
                      and 'tarea:vieja-1' in claves, f'{r} {sorted(claves)}')
            comprobar('Calendario (interfaz): nunca se usa window.confirm, alert ni prompt', await ev('window.__dialogosNavegador') == [])
            errores = [e for e in errores_canvas(A) if 'calendario' not in str(e).lower()]
            comprobar('Calendario (interfaz): sin errores de JavaScript', not errores, str(errores[:3]))
        finally:
            await conexion_a.close()
            await navegador_cdp.enviar('Target.disposeBrowserContext', browserContextId=contexto)


async def rueda(nav, selector, delta):
    """Mueve la rueda del ratón encima de un elemento, como una persona (no con scrollTo)."""
    punto = await nav.evaluar(f'(r => ({{ x: r.left + r.width / 2, y: r.top + Math.min(r.height / 2, 300) }}))'
                              f'(document.querySelector({json.dumps(selector)}).getBoundingClientRect())')
    await nav.enviar('Input.dispatchMouseEvent', type='mouseWheel', x=punto['x'], y=punto['y'], deltaX=0, deltaY=delta)
    await nav.esperar(700)


async def preparar_cajon_largo(nav):
    """Abre Hoy con el cajón abierto y con tareas de sobra para que el cajón no quepa en la pantalla; devuelve sus ids."""
    await nav.evaluar('location.hash = "#hoy/proximas"')   # Semana cierra el cajón al entrar; en Próximas sigue abierto
    await nav.esperar(600)
    # Hoy ya no apila todos los bloques: se alarga la página con un alto mínimo para que haya que bajar (se quita al limpiar)
    await nav.evaluar('document.querySelector("#contenido").style.minHeight = "3000px"; 0')
    ids = await nav.evaluar('(async () => { const ids = []; for (let n = 1; n <= 20; n++) '
                            'ids.push((await crearTarea({ titulo: "Tarea larga " + n, categoria: "otra" })).id); return ids; })()')
    await nav.esperar(600)
    if await nav.evaluar('document.querySelector("#cajon").hidden'):
        await nav.pulsar('#pestana-cajon', 400)
    await nav.evaluar('document.querySelector("#filtros-pendientes .boton-filtro").click(); window.scrollTo(0, 0); document.querySelector("#cajon").scrollTop = 0')
    await nav.esperar(500)
    return ids


async def probar_panel_lateral(nav, carpeta):
    """M-01: en PC el cajón (calendario y tareas) se desplaza por su cuenta, sin mover la página, y al revés."""
    ids = await preparar_cajon_largo(nav)
    estilo = await nav.evaluar('(e => ({ posicion: e.position, desbordar: e.overflowY, rebote: e.overscrollBehaviorY }))(getComputedStyle(document.querySelector("#cajon")))')
    comprobar('Panel lateral: fijo, con desplazamiento propio y sin arrastrar la página', estilo == {'posicion': 'sticky', 'desbordar': 'auto', 'rebote': 'contain'}, str(estilo))
    medidas = 'JSON.parse(JSON.stringify((c => ({ arriba: c.getBoundingClientRect().top, alto: c.getBoundingClientRect().height, tope: parseFloat(getComputedStyle(c).top), pantalla: innerHeight, desplazado: c.scrollTop, maximo: c.scrollHeight - c.clientHeight, pagina: scrollY }))(document.querySelector("#cajon"))))'
    inicio = await nav.evaluar(medidas)
    # Arriba del todo, entre la cabecera fija y el panel está la segunda fila de la cabecera (Excel, enlaces y copia)
    comprobar('Panel lateral: empieza bajo la cabecera y acaba justo al final de la pantalla',
              inicio['arriba'] >= inicio['tope'] and abs(inicio['arriba'] + inicio['alto'] - inicio['pantalla']) <= 1, str(inicio))
    comprobar('Panel lateral: con muchas tareas, tiene más contenido que alto', inicio['maximo'] > 0, str(inicio))

    # Sin barra a la vista; un fundido avisa de que queda contenido arriba o abajo
    barra = await nav.evaluar('(c => ({ estilo: getComputedStyle(c).scrollbarWidth, sitio: c.offsetWidth - c.clientWidth - parseFloat(getComputedStyle(c).borderLeftWidth) - parseFloat(getComputedStyle(c).borderRightWidth) }))(document.querySelector("#cajon"))')
    comprobar('Panel lateral: la barra de desplazamiento no se ve ni ocupa sitio', barra == {'estilo': 'none', 'sitio': 0}, str(barra))
    await nav.evaluar('document.querySelector("#cajon").scrollTop = 0')
    await nav.esperar(200)
    comprobar('Panel lateral arriba del todo: fundido solo abajo', await nav.evaluar(JS_FUNDIDO_CAJON) == {'arriba': False, 'abajo': True, 'mascara': True})
    await nav.evaluar('(c => { c.scrollTop = c.scrollHeight / 3; })(document.querySelector("#cajon"))')
    await nav.esperar(200)
    comprobar('Panel lateral a medias: fundido arriba y abajo', await nav.evaluar(JS_FUNDIDO_CAJON) == {'arriba': True, 'abajo': True, 'mascara': True})
    await nav.evaluar('(c => { c.scrollTop = c.scrollHeight; })(document.querySelector("#cajon"))')
    await nav.esperar(200)
    comprobar('Panel lateral abajo del todo: fundido solo arriba', await nav.evaluar(JS_FUNDIDO_CAJON) == {'arriba': True, 'abajo': False, 'mascara': True})
    await nav.evaluar('document.querySelector("#cajon").scrollTop = 0')
    await nav.esperar(200)

    await rueda(nav, '#cajon', 400)
    tras_rueda = await nav.evaluar(medidas)
    comprobar('Rueda sobre el panel: se mueve el panel y la página no', tras_rueda['desplazado'] > 0 and tras_rueda['pagina'] == inicio['pagina'], str(tras_rueda))
    await nav.evaluar('(c => { c.scrollTop = c.scrollHeight; })(document.querySelector("#cajon"))')
    await nav.esperar(200)
    await rueda(nav, '#cajon', 600)
    al_final = await nav.evaluar(medidas)
    comprobar('Rueda al final del panel: la página sigue quieta (no se «arrastra»)', al_final['pagina'] == inicio['pagina'] and al_final['desplazado'] >= al_final['maximo'] - 1, str(al_final))

    await nav.evaluar('document.querySelector("#cajon").scrollTop = 0')
    await rueda(nav, '#contenido', 500)
    pagina_movida = await nav.evaluar(medidas)
    comprobar('Rueda sobre la página: se mueve la página y el panel no', pagina_movida['pagina'] > inicio['pagina'] and pagina_movida['desplazado'] == 0, str(pagina_movida))
    comprobar('Al bajar la página, el panel sigue a la vista bajo la cabecera', abs(pagina_movida['arriba'] - pagina_movida['tope']) <= 1, str(pagina_movida))
    await nav.captura(os.path.join(carpeta, 'panel-lateral.png'))

    # Teclado: llevar el foco abajo del panel lo enseña; AvPág sobre un botón del panel mueve el panel, no la página
    pagina_antes = await nav.evaluar('scrollY')
    await nav.evaluar('document.querySelector("#form-nueva-tarea [type=submit]").focus()')
    await nav.esperar(300)
    visible = await nav.evaluar('(b => { const r = b.getBoundingClientRect(), c = document.querySelector("#cajon").getBoundingClientRect(); return r.top >= c.top && r.bottom <= c.bottom; })(document.querySelector("#form-nueva-tarea [type=submit]"))')
    comprobar('Teclado: el foco en «Añadir tarea» lo enseña dentro del panel, sin mover la página', visible and await nav.evaluar('scrollY') == pagina_antes)
    await nav.evaluar('document.querySelector("#cajon").scrollTop = 0; document.querySelector("#cerrar-cajon").focus()')
    await nav.esperar(200)
    await pulsar_tecla(nav, 'PageDown', 34)
    con_tecla = await nav.evaluar(medidas)
    comprobar('Teclado: AvPág con el foco en el panel desplaza el panel', con_tecla['desplazado'] > 0 and con_tecla['pagina'] == pagina_antes, str(con_tecla))

    # En móvil el cajón sigue siendo una hoja inferior (no cambia)
    await nav.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
    await nav.esperar(500)
    await nav.pulsar('#abrir-hoja', 400)
    hoja = await nav.evaluar('(c => ({ posicion: getComputedStyle(c).position, abajo: c.getBoundingClientRect().bottom, alto: c.getBoundingClientRect().height, pantalla: innerHeight }))(document.querySelector("#cajon"))')
    comprobar('Móvil: el cajón sigue siendo una hoja inferior (como mucho el 85 % de la pantalla)',
              hoja['posicion'] == 'fixed' and abs(hoja['abajo'] - hoja['pantalla']) <= 1 and hoja['alto'] <= hoja['pantalla'] * 0.85 + 1, str(hoja))
    await nav.evaluar('document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }))')
    await nav.enviar('Emulation.clearDeviceMetricsOverride')
    await nav.esperar(400)
    await nav.evaluar(f'Promise.all({json.dumps(ids)}.map(id => store.remove("tasks", id))).then(() => {{ window.scrollTo(0, 0); document.querySelector("#contenido").style.minHeight = ""; }})')
    await nav.esperar(500)
    # Si todo cabe (pantalla muy alta), no hay fundido
    await nav.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_ESCRITORIO, height=ALTO_PANTALLA_ENORME, deviceScaleFactor=1, mobile=False)
    await nav.esperar(500)
    cabe = await nav.evaluar('(c => c.scrollHeight <= c.clientHeight)(document.querySelector("#cajon"))')
    comprobar('Panel lateral sin nada más que ver: sin fundido', cabe and await nav.evaluar(JS_FUNDIDO_CAJON) == {'arriba': False, 'abajo': False, 'mascara': True})
    await nav.enviar('Emulation.clearDeviceMetricsOverride')
    await nav.esperar(400)
    await cerrar_cajon_si_abierto(nav)


# Devuelve si el cajón tiene fundido arriba y abajo, y si lleva la máscara que lo dibuja
JS_FUNDIDO_CAJON = '''(c => ({ arriba: c.hasAttribute("data-mas-arriba"), abajo: c.hasAttribute("data-mas-abajo"),
    mascara: getComputedStyle(c).maskImage.includes("linear-gradient") }))(document.querySelector("#cajon"))'''


# Devuelve las medidas de las partes fijas (para M-02 y M-04)
JS_PARTES_FIJAS = '''JSON.parse(JSON.stringify((() => {
    const caja = (selector) => { const e = document.querySelector(selector); return e ? e.getBoundingClientRect() : null; };
    const variable = (nombre) => parseFloat(getComputedStyle(document.documentElement).getPropertyValue(nombre));
    const enlace = caja('.menu-principal a[data-pagina="estudios"]');
    const tocado = document.elementFromPoint(enlace.left + enlace.width / 2, enlace.top + enlace.height / 2);
    return { pagina: scrollY, pantalla: innerHeight, ancho: document.documentElement.scrollWidth,
             cabecera: caja('.cabecera'), menu: caja('.menu-principal'), marca: caja('.marca'), barra: caja('.menu-principal'),
             cajon: caja('#cajon'), fija: variable('--alto-cabecera-fija'), barraMedida: variable('--alto-barra-inferior'),
             enlaceSeToca: !!tocado && !!tocado.closest('.menu-principal a[data-pagina="estudios"]'),
             fondo: getComputedStyle(document.querySelector('.cabecera')).backgroundColor };
})()))'''


# Recibe el selector de un elemento del contenido; lo deja justo debajo del borde de arriba de la pantalla
# (tapado por la cabecera) y lo enfoca. Devuelve dónde queda y dónde acaba la parte fija de la cabecera.
JS_ENFOCAR_TAPADO = '''(selector => {
    const elemento = [...document.querySelectorAll(selector)].filter(e => e.offsetParent)[%d];
    window.scrollTo(0, scrollY + elemento.getBoundingClientRect().top - 4);
    elemento.focus();
    return { arriba: elemento.getBoundingClientRect().top, abajo: elemento.getBoundingClientRect().bottom,
             fija: parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--alto-cabecera-fija")) };
})(%s)'''


# Salta a un elemento como lo hace la página (irAElemento: scrollIntoView) y devuelve dónde queda,
# junto a los altos de la cabecera fija y de la barra inferior.
JS_SALTAR_A = '''((selector, bloque) => {
    const elementos = [...document.querySelectorAll(selector)].filter(e => e.offsetParent);
    const elemento = bloque === "end" ? elementos[elementos.length - 1] : elementos[Math.min(2, elementos.length - 1)];
    elemento.scrollIntoView({ block: bloque });
    const r = elemento.getBoundingClientRect(), raiz = getComputedStyle(document.documentElement);
    return { arriba: r.top, abajo: r.bottom, pantalla: innerHeight,
                          fija: parseFloat(raiz.getPropertyValue("--alto-cabecera-fija")) + (document.querySelector(".subpestanas")?.offsetHeight || 0),
             barra: parseFloat(raiz.getPropertyValue("--alto-barra-inferior")) };
})'''


async def probar_cabecera_fija(nav, carpeta):
    """M-02: la navegación se ve siempre al bajar: barra lateral en PC; en móvil, barra superior y barra de páginas abajo."""
    ids = await preparar_cajon_largo(nav)
    arriba = await nav.evaluar(JS_PARTES_FIJAS)
    comprobar('Barra lateral (PC): pegada a la izquierda, de 208 px y a todo el alto; no tapa nada por arriba (alto fijo 0)',
              arriba['cabecera']['left'] == 0 and arriba['cabecera']['top'] == 0 and arriba['cabecera']['width'] == 208
              and abs(arriba['cabecera']['height'] - arriba['pantalla']) <= 1 and arriba['fija'] == 0 and arriba['barraMedida'] == 0, str(arriba['cabecera']))
    comprobar('Cabecera fija: fondo opaco', arriba['fondo'].startswith('rgb(') , arriba['fondo'])
    await nav.evaluar('window.scrollTo(0, 800)')
    await nav.esperar(300)
    abajo = await nav.evaluar(JS_PARTES_FIJAS)
    comprobar('PC al bajar: la barra lateral sigue en su sitio y el menú se puede pulsar',
              abajo['pagina'] > 0 and abajo['cabecera']['top'] == 0 and abajo['enlaceSeToca'], f"{abajo['pagina']} {abajo['cabecera']}")
    comprobar('PC al bajar: el panel lateral empieza arriba del todo y llega al final de la pantalla',
              abs(abajo['cajon']['top']) <= 1 and abs(abajo['cajon']['bottom'] - abajo['pantalla']) <= 1, str(abajo['cajon']))
    comprobar('PC arriba del todo: el panel lateral también cabe entero', abs(arriba['cajon']['bottom'] - arriba['pantalla']) <= 1, str(arriba['cajon']))
    enfocado = await nav.evaluar(JS_ENFOCAR_TAPADO % (2, json.dumps('#contenido button')))
    comprobar('PC: lo que se enfoca no queda tapado por la cabecera', enfocado['arriba'] >= enfocado['fija'], str(enfocado))
    salto = await nav.evaluar(JS_SALTAR_A + '("#contenido .tarjeta", "start")')
    comprobar('PC: saltar a una sección la deja justo bajo la cabecera (scroll-padding-top)', abs(salto['arriba'] - (salto['fija'] + 8)) <= 1, str(salto))
    await nav.captura(os.path.join(carpeta, 'cabecera-fija-pc.png'))
    # Las opciones de la copia se despliegan dentro de la barra lateral, que se desplaza por su cuenta si no caben
    await nav.evaluar('document.querySelector("#menu-copia").open = true; document.querySelector("#menu-copia .desplegable-panel button:last-of-type").scrollIntoView()')
    await nav.esperar(200)
    menu = await nav.evaluar('(p => ({ arriba: p.getBoundingClientRect().top, abajo: p.getBoundingClientRect().bottom, pantalla: innerHeight }))(document.querySelector("#menu-copia .desplegable-panel button:last-of-type"))')
    comprobar('PC: las opciones de la copia se pueden alcanzar en la pantalla', menu['arriba'] >= 0 and menu['abajo'] <= menu['pantalla'], str(menu))
    await nav.evaluar('document.querySelector("#menu-copia").open = false')
    await nav.esperar(200)
    await nav.pulsar('.menu-principal a[data-pagina="estudios"]', 800)
    comprobar('PC al bajar: pulsar «Estudios» en el menú cambia de página', await nav.evaluar('location.hash') == '#estudios')
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(600)
    await cerrar_cajon_si_abierto(nav)
    await nav.evaluar('window.scrollTo(0, 600)')
    await nav.esperar(300)
    pestana = await nav.evaluar('(p => p.getBoundingClientRect().top)(document.querySelector("#pestana-cajon"))')
    comprobar('PC: la pestaña del cajón cerrado queda a la vista, a la derecha', pestana >= 0, str(pestana))

    # Móvil: la barra superior se queda arriba y las páginas abajo; sus altos están medidos
    await nav.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
    await nav.evaluar('window.scrollTo(0, 0)')
    await nav.esperar(600)
    movil_arriba = await nav.evaluar(JS_PARTES_FIJAS)
    comprobar('Móvil arriba del todo: se ve la barra superior entera', movil_arriba['marca']['top'] >= 0 and movil_arriba['cabecera']['top'] == 0, str(movil_arriba['cabecera']))
    comprobar('Móvil: el alto fijo medido es el de la barra superior', abs(movil_arriba['fija'] - movil_arriba['cabecera']['height']) <= 1, str(movil_arriba['fija']))
    await nav.evaluar('window.scrollTo(0, 900)')
    await nav.esperar(300)
    movil = await nav.evaluar(JS_PARTES_FIJAS)
    comprobar('Móvil al bajar: la barra superior sigue arriba y las páginas abajo se pueden pulsar', movil['pagina'] > 0 and movil['cabecera']['top'] == 0 and movil['enlaceSeToca'], str(movil['cabecera']))
    comprobar('Móvil al bajar: la marca sigue a la vista', movil['marca']['top'] >= 0 and movil['marca']['bottom'] <= movil['cabecera']['bottom'], str(movil['marca']))
    comprobar('Móvil: la barra de páginas sigue abajo y su alto está medido',
              abs(movil['barra']['bottom'] - movil['pantalla']) <= 1 and abs(movil['barraMedida'] - movil['barra']['height']) <= 1, str(movil['barra']))
    comprobar('Móvil al bajar: sin scroll horizontal', movil['ancho'] <= ANCHO_MOVIL, str(movil['ancho']))
    enfocado = await nav.evaluar(JS_ENFOCAR_TAPADO % (2, json.dumps('#contenido button')))
    comprobar('Móvil: lo enfocado no queda bajo la barra superior', enfocado['arriba'] >= enfocado['fija'], str(enfocado))
    salto = await nav.evaluar(JS_SALTAR_A + '("#contenido .tarjeta", "start")')
    comprobar('Móvil: saltar a una sección la deja justo bajo la barra superior', abs(salto['arriba'] - (salto['fija'] + 8)) <= 1, str(salto))
    salto = await nav.evaluar(JS_SALTAR_A + '("#contenido button", "end")')
    comprobar('Móvil: saltar a lo último lo deja justo encima de la barra inferior (scroll-padding-bottom)',
              abs(salto['abajo'] - (salto['pantalla'] - salto['barra'] - 8)) <= 1, str(salto))
    # Lo último de la página, al enfocarlo, queda por encima de la barra inferior
    ultimo = await nav.evaluar('''(() => { const botones = [...document.querySelectorAll("#contenido button, #contenido a, #contenido input")].filter(e => e.offsetParent);
        const ultimo = botones[botones.length - 1]; window.scrollTo(0, 0); ultimo.focus();
        return { abajo: ultimo.getBoundingClientRect().bottom, barra: document.querySelector(".menu-principal").getBoundingClientRect().top }; })()''')
    comprobar('Móvil: lo enfocado no queda tapado por la barra inferior', ultimo['abajo'] <= ultimo['barra'], str(ultimo))
    await nav.captura(os.path.join(carpeta, 'cabecera-fija-movil.png'))
    await nav.pulsar('#abrir-hoja', 400)
    tapada = await nav.evaluar('(r => !document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2).closest(".cabecera"))(document.querySelector(".menu-principal a").getBoundingClientRect())')
    comprobar('Móvil: con la hoja abierta, el fondo oscuro tapa también la barra de páginas', tapada)
    await nav.evaluar('document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }))')
    await nav.enviar('Emulation.clearDeviceMetricsOverride')
    await nav.esperar(400)
    await nav.evaluar(f'Promise.all({json.dumps(ids)}.map(id => store.remove("tasks", id))).then(() => {{ window.scrollTo(0, 0); document.querySelector("#contenido").style.minHeight = ""; }})')
    await nav.esperar(500)


# Simula la capacidad «downloads» de claude.ai: guarda los nombres que se le ofrecen y responde
# según window.respuestaDescarga ('aceptar' o 'rechazar'). Desde M-05 la copia es un solo .json, con el resumen dentro.
JS_SIMULAR_DESCARGAS_CLAUDE = '''(() => {
    window.ofrecidos = [];
    window.contenidosOfrecidos = [];
    window.claude = { use: async (capacidad) => capacidad !== "downloads" ? null : {
        save: async ({ filename, data }) => {
            ofrecidos.push(filename);
            contenidosOfrecidos.push(data);
            if (respuestaDescarga === "rechazar") throw Object.assign(new Error("declined"), { code: "declined" });
        } } };
})()'''


async def exportar_con_respuesta(nav, accion, respuesta):
    """Pulsa el botón de la copia contestando al diálogo de claude.ai; devuelve lo que se ve."""
    await nav.evaluar(f'window.respuestaDescarga = {json.dumps(respuesta)}; ofrecidos = []; contenidosOfrecidos = []')
    await nav.pulsar(f'[data-accion="{accion}"]', 900)
    return await nav.evaluar('''(async () => ({ ultimaCopia: (await leerAjustes()).ultimaCopia ?? null, ofrecidos,
        cabecera: document.querySelector("#texto-copia").textContent, aviso: document.querySelector("#notificacion-texto").textContent }))()''')


async def probar_ultima_copia_en_claude(nav):
    """M-03: «Última copia» en claude.ai, con la capacidad «downloads» simulada (aceptar y rechazar)."""
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(500)
    copia_antes = await nav.evaluar('leerAjustes().then(a => a.ultimaCopia ?? null)')
    await nav.evaluar(JS_SIMULAR_DESCARGAS_CLAUDE)
    hace_tres = await nav.evaluar('sumarDias(obtenerHoy(), -3)')
    await nav.evaluar(f'guardarAjuste({{ ultimaCopia: "{hace_tres}" }})')
    await nav.esperar(400)

    aceptada = await exportar_con_respuesta(nav, 'exportar', 'aceptar')
    comprobar('claude.ai · copia aceptada: «Última copia: hoy» y «Copia descargada»',
              aceptada['ultimaCopia'] == await nav.evaluar('obtenerHoy()') and aceptada['cabecera'] == 'Última copia: hoy'
              and aceptada['aviso'].startswith('Copia descargada') and len(aceptada['ofrecidos']) == 1 and aceptada['ofrecidos'][0].endswith('.json'), str(aceptada))

    await nav.evaluar(f'guardarAjuste({{ ultimaCopia: "{hace_tres}" }})')
    await nav.esperar(400)
    rechazada = await exportar_con_respuesta(nav, 'exportar', 'rechazar')
    comprobar('claude.ai · copia rechazada: la fecha vuelve a la de antes y avisa «No se ha guardado la copia»',
              rechazada['ultimaCopia'] == hace_tres and rechazada['cabecera'] == 'Última copia: hace 3 días'
              and rechazada['aviso'] == 'No se ha guardado la copia.', str(rechazada))

    await nav.evaluar('guardarAjuste({ ultimaCopia: undefined })')
    await nav.esperar(400)
    nunca = await exportar_con_respuesta(nav, 'exportar', 'rechazar')
    comprobar('claude.ai · primera copia rechazada: sigue «nunca»', nunca['ultimaCopia'] is None and nunca['cabecera'] == 'Última copia: nunca', str(nunca))

    await nav.evaluar(f'delete window.claude; guardarAjuste({{ ultimaCopia: {json.dumps(copia_antes)} ?? undefined }}); document.querySelector("#notificacion").hidden = true')
    await nav.esperar(400)



TEXTO_BOTON_COPIA = 'Descargar copia (.json, con resumen)'
# Pulsa el botón de la copia buscándolo por su texto, como lo ve el usuario; devuelve false si no está.
JS_PULSAR_BOTON_COPIA = f'''(() => {{
    const boton = [...document.querySelectorAll("#menu-copia button")].find(b => b.textContent === {json.dumps(TEXTO_BOTON_COPIA)});
    if (boton) boton.click();
    return !!boton;
}})()'''
# Devuelve todas las colecciones con sus documentos ordenados por id, para comparar dos estados de los datos.
JS_DATOS_ORDENADOS = '''leerTodasLasColecciones().then(c => JSON.stringify(Object.keys(c).sort().map(n =>
    [n, c[n].slice().sort((a, b) => String(a.id).localeCompare(String(b.id)))])))'''


async def pulsar_boton_copia(nav, respuesta):
    """Pulsa «Descargar copia (.json, con resumen)» contestando al diálogo de claude.ai; devuelve si estaba y lo que se ve."""
    await nav.evaluar(f'window.respuestaDescarga = {json.dumps(respuesta)}; ofrecidos = []; contenidosOfrecidos = []')
    estaba = await nav.evaluar(JS_PULSAR_BOTON_COPIA)
    await nav.esperar(900)
    vista = await nav.evaluar('''(async () => ({ ultimaCopia: (await leerAjustes()).ultimaCopia ?? null, ofrecidos,
        cabecera: document.querySelector("#texto-copia").textContent, avisoNaranja: !!document.querySelector(".aviso-copia") }))()''')
    return {'estaba': estaba, **vista}


async def probar_copia_con_resumen(nav):
    """M-05: un solo botón y una sola descarga con el resumen dentro del .json; restaurar lo ignora; el aviso de los
    días sin copia se sigue contando desde la última descarga correcta."""
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(500)
    copia_antes = await nav.evaluar('leerAjustes().then(a => a.ultimaCopia ?? null)')
    await nav.evaluar(JS_SIMULAR_DESCARGAS_CLAUDE)

    botones = await nav.evaluar('[...document.querySelectorAll("#menu-copia button")].map(b => b.textContent)')
    comprobar(f'M-05 · un solo botón de descargar, «{TEXTO_BOTON_COPIA}», y ninguno de «copia y resumen»',
              botones.count(TEXTO_BOTON_COPIA) == 1 and not any('resumen (.json + .md)' in b or b == 'Descargar copia (.json)' for b in botones)
              and not await nav.evaluar('!!document.querySelector(\'[data-accion="exportar-md"]\')'), str(botones))

    vista = await pulsar_boton_copia(nav, 'aceptar')
    contenidos = await nav.evaluar('contenidosOfrecidos.map(String)')
    copia = json.loads(contenidos[0]) if len(contenidos) == 1 and vista['ofrecidos'][0].endswith('.json') else {}
    hoy = await nav.evaluar('obtenerHoy()')
    resumen = copia.get('resumen')
    comprobar('M-05 · una sola confirmación: un .json que lleva el resumen en líneas (título con la fecha, tareas y proyectos)',
              vista['estaba'] and len(vista['ofrecidos']) == 1 and isinstance(resumen, list) and all(isinstance(l, str) for l in resumen)
              and resumen[0] == f'# Copia del panel · {hoy}' and '## Tareas pendientes' in resumen and '## Proyectos' in resumen
              and not any('\n' in l for l in resumen), f"{vista} {str(resumen)[:200]}")

    # Restaurar: la misma copia, con un campo que el panel no conoce y sin resumen (como las antiguas) dejan lo mismo
    if resumen:
        await importar_copia_de_prueba(nav, copia)
        con_resumen = await nav.evaluar(JS_DATOS_ORDENADOS)
        await importar_copia_de_prueba(nav, {**copia, 'campoQueNoConoce': ['algo']})
        con_campo_nuevo = await nav.evaluar(JS_DATOS_ORDENADOS)
        await importar_copia_de_prueba(nav, {k: v for k, v in copia.items() if k != 'resumen'})
        sin_resumen = await nav.evaluar(JS_DATOS_ORDENADOS)
    iguales = bool(resumen) and con_resumen == con_campo_nuevo == sin_resumen and await nav.contar_tareas() == len(copia['colecciones']['tasks'])
    comprobar('M-05 · restaurar la copia nueva (con resumen), con un campo desconocido o sin resumen deja los mismos datos',
              iguales, 'la copia no lleva resumen' if not resumen else '')

    # El aviso naranja de los días sin copia se cuenta desde la última descarga guardada, no desde el intento
    hace_aviso = await nav.evaluar(f'sumarDias(obtenerHoy(), -{DIAS_AVISO_COPIA})')
    await nav.evaluar(f'guardarAjuste({{ ultimaCopia: "{hace_aviso}" }})')
    await nav.esperar(400)
    rechazada = await pulsar_boton_copia(nav, 'rechazar')
    aceptada = await pulsar_boton_copia(nav, 'aceptar')
    comprobar(f'M-05 · con el botón único, rechazar deja el aviso de los {DIAS_AVISO_COPIA} días y su fecha; aceptar lo quita',
              rechazada['estaba'] and rechazada['ultimaCopia'] == hace_aviso and rechazada['avisoNaranja']
              and rechazada['cabecera'] == f'Última copia: hace {DIAS_AVISO_COPIA} días'
              and aceptada['ultimaCopia'] == hoy and not aceptada['avisoNaranja'] and aceptada['cabecera'] == 'Última copia: hoy',
              f'{rechazada} {aceptada}')

    await nav.evaluar(f'delete window.claude; guardarAjuste({{ ultimaCopia: {json.dumps(copia_antes)} ?? undefined }}); document.querySelector("#notificacion").hidden = true')
    await nav.esperar(400)


# Simula «downloads» con respuestas que da la prueba cuando quiere: cada save() queda pendiente en
# window.__confirmaciones hasta que se llama a su aceptar() o fallar(codigo).
JS_SIMULAR_CONFIRMACIONES_PENDIENTES = '''(() => {
    window.ofrecidos = [];
    window.__confirmaciones = [];
    window.claude = { use: async (capacidad) => capacidad !== "downloads" ? null : {
        save: ({ filename }) => new Promise((aceptar, rechazar) => {
            ofrecidos.push(filename);
            __confirmaciones.push({ aceptar: () => aceptar({ status: "saved" }),
                                    fallar: (codigo) => rechazar(Object.assign(new Error(codigo), { code: codigo })) });
        }) } };
})()'''
# Abre el menú de la copia y pulsa «Descargar copia» como con el teclado (cada uno enfocado antes de pulsarlo).
JS_PULSAR_COPIA_CON_TECLADO = '''(() => {
    const menu = document.querySelector("#menu-copia summary");
    menu.focus(); menu.click();
    const boton = document.querySelector('[data-accion="exportar"]');
    boton.focus(); boton.click();
    return 0;
})()'''
JS_ESTADO_ESPERA_COPIA = '''(async () => {
    const barra = document.querySelector("#barra-sincronizacion"), progreso = document.querySelector("#barra-sincronizacion-progreso");
    const texto = document.querySelector("#barra-sincronizacion-texto"), activo = document.activeElement;
    return { foco: activo === document.querySelector("#menu-copia summary") ? "Copia de seguridad" : (activo.id || activo.tagName),
        botonDesactivado: document.querySelector('[data-accion="exportar"]').getAttribute("aria-disabled"),
        menuAbierto: document.querySelector("#menu-copia").open,
        barra: !barra.hidden && barra.getClientRects().length > 0, textoBarra: texto.textContent, vivo: texto.getAttribute("aria-live"),
        rol: progreso.getAttribute("role"), valor: progreso.getAttribute("aria-valuenow"),
        relleno: document.querySelector("#barra-sincronizacion-relleno").getBoundingClientRect().width,
        aviso: document.querySelector("#notificacion-texto").textContent, ofrecidos: ofrecidos.length,
        ultimaCopia: (await leerAjustes()).ultimaCopia ?? null };
})()'''
TEXTO_ESPERANDO_DESCARGA = 'Esperando a que aceptes la descarga…'
TEXTO_COPIA_SIN_RESPUESTA = 'No he recibido respuesta a la descarga. Si la aceptaste, comprueba que el fichero se guardó.'
MS_UN_MINUTO = 60 * 1000


async def empezar_copia_pendiente(nav, ultima_copia):
    """Deja «Última copia» en esa fecha, pulsa «Descargar copia» y devuelve lo que se ve con la confirmación abierta."""
    await nav.evaluar(f'guardarAjuste({{ ultimaCopia: "{ultima_copia}" }}); document.querySelector("#notificacion-texto").textContent = ""; 0')
    await nav.esperar(300)
    await nav.evaluar(JS_RELOJ_SIMULADO_BARRA)
    await nav.evaluar('ofrecidos = []; __confirmaciones = []; 0')
    await nav.evaluar(JS_PULSAR_COPIA_CON_TECLADO)
    await nav.esperar(500)
    return await nav.evaluar(JS_ESTADO_ESPERA_COPIA)


async def estado_tras(nav, guion):
    """Ejecuta un guion (contestar la confirmación o pasar el reloj) y devuelve lo que se ve después."""
    await nav.evaluar(guion + '; 0')
    await nav.esperar(600)
    return await nav.evaluar(JS_ESTADO_ESPERA_COPIA)


async def probar_barra_espera_descarga(nav):
    """M-05: barra «Esperando a que aceptes la descarga» con la confirmación de Claude simulada y el reloj de la barra
    simulado: foco y botón con aria-disabled, respuesta que falla, que no llega (3 minutos) y que llega tarde."""
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(500)
    copia_antes = await nav.evaluar('leerAjustes().then(a => a.ultimaCopia ?? null)')
    await nav.evaluar('window.__relojBarraReal = relojBarra; 0')
    await nav.evaluar(JS_SIMULAR_CONFIRMACIONES_PENDIENTES)
    hoy = await nav.evaluar('obtenerHoy()')
    hace_tres = await nav.evaluar('sumarDias(obtenerHoy(), -3)')

    # 1. Foco y botón mientras se espera, y la barra sin avance
    esperando = await empezar_copia_pendiente(nav, hace_tres)
    pasado_un_minuto = await estado_tras(nav, f'window.__t += {MS_UN_MINUTO}; actualizarBarraSincronizacion()')
    comprobar('M-05 · esperando: barra «Esperando a que aceptes la descarga…», anunciada (aria-live), sin valor y vacía, también al minuto',
              all(e['barra'] and e['textoBarra'] == TEXTO_ESPERANDO_DESCARGA and e['vivo'] == 'polite' and e['rol'] == 'progressbar'
                  and e['valor'] is None and e['relleno'] == 0 for e in (esperando, pasado_un_minuto)), f'{esperando} {pasado_un_minuto}')
    await nav.evaluar('document.querySelector("#menu-copia summary").click(); 0')
    await nav.esperar(200)
    reabierto = await nav.evaluar(JS_ESTADO_ESPERA_COPIA)
    otra_vez = await estado_tras(nav, 'document.querySelector(\'[data-accion="exportar"]\').click()')
    comprobar('M-05 · esperando: el foco está en «Copia de seguridad»; al reabrir el menú, «Descargar copia» sale con aria-disabled y no abre otra confirmación',
              esperando['foco'] == 'Copia de seguridad' and not esperando['menuAbierto'] and reabierto['menuAbierto']
              and reabierto['botonDesactivado'] == 'true' and otra_vez['ofrecidos'] == 1 and otra_vez['foco'] == 'Copia de seguridad',
              f'{esperando} {reabierto} {otra_vez}')
    aceptada = await estado_tras(nav, '__confirmaciones[0].aceptar()')
    comprobar('M-05 · aceptada: la barra se va, «Copia descargada…», el foco sigue en «Copia de seguridad» y el botón se reactiva',
              not aceptada['barra'] and aceptada['aviso'].startswith('Copia descargada') and aceptada['ultimaCopia'] == hoy
              and aceptada['foco'] == 'Copia de seguridad' and aceptada['botonDesactivado'] is None, str(aceptada))

    # 2. Una respuesta que falla (un error de Claude, no un «no»)
    esperando = await empezar_copia_pendiente(nav, hace_tres)
    fallida = await estado_tras(nav, '__confirmaciones[0].fallar("unavailable")')
    comprobar('M-05 · respuesta que falla: la barra que esperaba se va, «No se ha guardado la copia.», la fecha no cambia y el botón se reactiva',
              esperando['barra'] and not fallida['barra'] and fallida['aviso'] == 'No se ha guardado la copia.'
              and fallida['ultimaCopia'] == hace_tres and fallida['botonDesactivado'] is None, f'{esperando} {fallida}')

    # 3. Una respuesta que no llega: a los 3 minutos se deja de esperar; luego llega un sí
    await empezar_copia_pendiente(nav, hace_tres)
    sin_respuesta = await estado_tras(nav, f'window.__t += {3 * MS_UN_MINUTO}; window.__despues.splice(0).forEach(f => f())')
    comprobar('M-05 · sin respuesta a los 3 minutos: la barra se va, sale el aviso, la fecha no cambia, el botón se reactiva y el foco sigue en el menú',
              not sin_respuesta['barra'] and sin_respuesta['aviso'] == TEXTO_COPIA_SIN_RESPUESTA and sin_respuesta['ultimaCopia'] == hace_tres
              and sin_respuesta['botonDesactivado'] is None and sin_respuesta['foco'] == 'Copia de seguridad', str(sin_respuesta))
    tarde = await estado_tras(nav, '__confirmaciones[0].aceptar()')
    comprobar('M-05 · aceptada después de los 3 minutos: se apunta la fecha de la copia (hoy) y sale «Copia descargada…»',
              sin_respuesta['aviso'] == TEXTO_COPIA_SIN_RESPUESTA and tarde['ultimaCopia'] == hoy and tarde['aviso'].startswith('Copia descargada')
              and not tarde['barra'], f'{sin_respuesta} {tarde}')

    # 4. Sin respuesta y luego un no: no se apunta nada ni sale otro aviso
    await empezar_copia_pendiente(nav, hace_tres)
    sin_respuesta = await estado_tras(nav, f'window.__t += {3 * MS_UN_MINUTO}; window.__despues.splice(0).forEach(f => f())')
    await nav.evaluar('document.querySelector("#notificacion-texto").textContent = ""; 0')
    no_tardio = await estado_tras(nav, '__confirmaciones[0].fallar("declined")')
    comprobar('M-05 · rechazada después de los 3 minutos: la fecha sigue como estaba y no sale otro aviso',
              sin_respuesta['aviso'] == TEXTO_COPIA_SIN_RESPUESTA and no_tardio['ultimaCopia'] == hace_tres and no_tardio['aviso'] == ''
              and not no_tardio['barra'], f'{sin_respuesta} {no_tardio}')

    await nav.evaluar(f'relojBarra = window.__relojBarraReal; delete window.claude; guardarAjuste({{ ultimaCopia: {json.dumps(copia_antes)} ?? undefined }}); '
                      'document.querySelector("#notificacion").hidden = true; document.querySelector("#barra-sincronizacion").hidden = true; 0')
    await nav.esperar(400)

JS_TAMANO = '''(() => ({ escala: getComputedStyle(document.documentElement).getPropertyValue("--escala").trim(),
    letraRaiz: parseFloat(getComputedStyle(document.documentElement).fontSize),
    guardado: (() => { try { return localStorage.getItem("panel-dispositivo:tamanoTexto"); } catch (e) { return "sin acceso"; } })(),
    menor: document.querySelector("#texto-menor").getAttribute("aria-disabled"),
    mayor: document.querySelector("#texto-mayor").getAttribute("aria-disabled"),
    nombreMayor: document.querySelector("#texto-mayor").getAttribute("aria-label") }))()'''

PAGINAS_A_REVISAR = ['#hoy', '#estudios', '#proyectos', '#hogar/tareas', '#hogar/menu', '#hogar/platos', '#hogar/balance', '#ajustes/dispositivo', '#ajustes/estudios']


async def revisar_paginas_a_tamano(nav, nombre, ancho_maximo):
    """Recorre las páginas y devuelve las que tienen scroll horizontal y los objetivos táctiles de menos de 44 px."""
    anchas, pequenos = [], []
    for pagina in PAGINAS_A_REVISAR:
        await nav.evaluar(f'location.hash = "{pagina}"; window.scrollTo(0, 0)')
        await nav.esperar(700)
        ancho = await nav.evaluar('document.documentElement.scrollWidth')
        if ancho > ancho_maximo:
            culpables = await nav.evaluar(f'[...document.querySelectorAll("body *")].filter(e => e.getBoundingClientRect().right > {ancho_maximo} + 1 && e.offsetParent).slice(0, 3).map(e => e.tagName + "." + e.className)')
            anchas.append(f'{pagina}: {ancho} {culpables}')
        cuantos = await nav.evaluar(f'[...document.querySelectorAll("button, summary, .menu-principal a, .boton, .opciones-chip span")].filter(e => e.getClientRects().length && !e.closest("[hidden]") && getComputedStyle(e).visibility !== "hidden").filter(e => e.getBoundingClientRect().height < {TOQUE_MINIMO_PX} - 0.5).map(e => e.id || e.className || e.tagName)')
        if cuantos:
            pequenos.append(f'{pagina}: {cuantos[:3]}')
    return anchas, pequenos


async def probar_tamano_texto(nav, carpeta):
    """M-04: tamaño del texto de cada dispositivo (85–150 %), con A− y A+; las alturas fijas lo tienen en cuenta."""
    await nav.evaluar('location.hash = "#hoy"; window.scrollTo(0, 0)')
    await nav.esperar(600)
    await poner_tamano(nav, 100)
    normal = await nav.evaluar(JS_TAMANO)
    letra_normal_h1 = await nav.evaluar('parseFloat(getComputedStyle(document.querySelector("h1")).fontSize)')
    comprobar('Tamaño del texto: al 100 %, la letra es la de siempre (16 px; título 28 px, Moderno)', normal['letraRaiz'] == 16 and letra_normal_h1 == 28, f'{normal} {letra_normal_h1}')

    # A+ hasta el máximo y A− hasta el mínimo, con los botones de la cabecera
    vistos = []
    for _ in range(4):
        await nav.pulsar('#texto-mayor', 200)
        vistos.append((await nav.evaluar(JS_TAMANO))['escala'])
    maximo = await nav.evaluar(JS_TAMANO)
    comprobar('A+: 115, 130 y 150 %, y ahí se para', vistos == ['1.15', '1.3', '1.5', '1.5'], str(vistos))
    comprobar('A+ al máximo: queda desactivado (aria-disabled) y dice el tamaño actual', maximo['mayor'] == 'true' and maximo['menor'] == 'false' and '150 %' in maximo['nombreMayor'], str(maximo))
    comprobar('Al cambiar el tamaño se anuncia («Texto al 150 %»)', await nav.texto('#notificacion-texto') == 'Texto al 150 %.')
    comprobar('A+: crece todo el texto (título de 28 a 42 px, Moderno)', await nav.evaluar('parseFloat(getComputedStyle(document.querySelector("h1")).fontSize)') == 42)
    comprobar('A+: los objetivos táctiles siguen siendo de 44 px (solo cambia el texto)', await nav.evaluar('document.querySelector("#texto-mayor").offsetWidth') >= TOQUE_MINIMO_PX)
    vistos = []
    for _ in range(5):
        await nav.pulsar('#texto-menor', 200)
        vistos.append((await nav.evaluar(JS_TAMANO))['escala'])
    minimo = await nav.evaluar(JS_TAMANO)
    comprobar('A−: 130, 115, 100 y 85 %, y ahí se para', vistos == ['1.3', '1.15', '1', '0.85', '0.85'], str(vistos))
    comprobar('A− al mínimo: queda desactivado y el foco no se pierde', minimo['menor'] == 'true' and await nav.evaluar('document.activeElement.id') in ('texto-menor', ''), str(minimo))

    # Es de este dispositivo: localStorage del navegador, no la base compartida ni la copia
    await nav.pulsar('#texto-mayor', 200)
    await nav.pulsar('#texto-mayor', 200)
    await nav.pulsar('#texto-mayor', 200)
    comprobar('Se guarda en el navegador (clave fuera del Store)', (await nav.evaluar(JS_TAMANO))['guardado'] == '130'
              and not await nav.evaluar('"panel-dispositivo:tamanoTexto".startsWith(PREFIJO_CLAVES)'))
    datos = await nav.evaluar('leerTodasLasColecciones().then(c => JSON.stringify(c))')
    comprobar('No va en la base compartida ni en la copia de seguridad', 'tamano' not in datos.lower() and 'escala' not in datos.lower())
    await nav.evaluar('location.reload()')
    await nav.esperar(1500)
    comprobar('Al volver a abrir el panel, sigue al 130 %', (await nav.evaluar(JS_TAMANO))['escala'] == '1.3')
    await nav.evaluar('localStorage.setItem("panel-dispositivo:tamanoTexto", "999"); location.reload()')
    await nav.esperar(1500)
    comprobar('Un valor guardado raro se ignora (100 %)', (await nav.evaluar(JS_TAMANO))['escala'] == '1')

    # Ajustes · Este dispositivo
    await nav.evaluar('location.hash = "#ajustes/dispositivo"')
    await nav.esperar(700)
    comprobar('Ajustes: grupo «Este dispositivo» con cinco tamaños y el actual marcado',
              await nav.evaluar('[...document.querySelectorAll("input[name=tamano-texto]")].map(e => e.value).join()') == '85,100,115,130,150'
              and await nav.evaluar('document.querySelector("input[name=tamano-texto]:checked").value') == '100')
    comprobar('Ajustes: «Este dispositivo» dice que no viaja en la copia', 'ni viajan en la copia' in await nav.texto('.titulo-pagina'))
    comprobar('Ajustes: «Este dispositivo» también entre los grupos de Ajustes', await nav.evaluar('!!document.querySelector("[role=tab][data-subpestana=dispositivo]")'))
    await nav.evaluar('(o => { o.click(); })(document.querySelector("input[name=tamano-texto][value=\\"115\\"]"))')
    await nav.esperar(300)
    comprobar('Ajustes: elegir 115 % se aplica al momento y se guarda', (await nav.evaluar(JS_TAMANO))['escala'] == '1.15' and (await nav.evaluar(JS_TAMANO))['guardado'] == '115')
    await nav.pulsar('#texto-mayor', 300)
    comprobar('Ajustes: A+ en la cabecera también marca la opción', await nav.evaluar('document.querySelector("input[name=tamano-texto]:checked").value') == '130')

    # Al 150 %: las alturas de la cabecera fija y del panel lateral se recalculan (PC)
    ids = await preparar_cajon_largo(nav)
    await poner_tamano(nav, 150)
    await nav.evaluar('window.scrollTo(0, 800)')
    await nav.esperar(400)
    grande = await nav.evaluar(JS_PARTES_FIJAS)
    comprobar('150 % en PC: la barra lateral sigue a todo el alto (se desplaza por su cuenta) y no tapa nada por arriba (alto fijo 0)',
              abs(grande['cabecera']['height'] - grande['pantalla']) <= 1 and grande['fija'] == 0, f"{grande['cabecera']} {grande['fija']}")
    comprobar('150 % en PC: el panel lateral sigue arriba del todo y hasta el final de la pantalla',
              abs(grande['cajon']['top']) <= 1 and abs(grande['cajon']['bottom'] - grande['pantalla']) <= 1, str(grande['cajon']))
    comprobar('150 % en PC: el menú se ve y se puede pulsar al bajar', grande['cabecera']['top'] == 0 and grande['enlaceSeToca'])
    salto = await nav.evaluar(JS_SALTAR_A + '("#contenido .tarjeta", "start")')
    comprobar('150 % en PC: saltar a una sección la deja arriba (scroll-padding-top)', abs(salto['arriba'] - (salto['fija'] + 8)) <= 1, str(salto))
    await nav.captura(os.path.join(carpeta, 'texto-150-pc.png'))
    anchas, pequenos = await revisar_paginas_a_tamano(nav, '150 % PC', ANCHO_ESCRITORIO)
    comprobar('150 % en PC: sin scroll horizontal en ninguna página', not anchas, str(anchas))

    # Móvil a 390 px: todos los tamaños sin scroll horizontal y con objetivos de 44 px; la barra y la fila de páginas, medidas
    await nav.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
    await nav.esperar(500)
    for tamano in TAMANOS_PRUEBA_MOVIL:
        await poner_tamano(nav, tamano)
        anchas, pequenos = await revisar_paginas_a_tamano(nav, f'{tamano} % móvil', ANCHO_MOVIL)
        comprobar(f'{tamano} % en móvil (390 px): sin scroll horizontal en ninguna página', not anchas, str(anchas))
        comprobar(f'{tamano} % en móvil: objetivos táctiles ≥ {TOQUE_MINIMO_PX} px', not pequenos, str(pequenos))
    await poner_tamano(nav, 150)
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(700)
    await nav.captura(os.path.join(carpeta, 'texto-150-movil.png'))
    await nav.evaluar('window.scrollTo(0, 900)')
    await nav.esperar(400)
    movil = await nav.evaluar(JS_PARTES_FIJAS)
    comprobar('150 % en móvil: al bajar queda la barra superior, medida de nuevo, y las páginas de abajo se pueden pulsar',
              abs(movil['cabecera']['top']) <= 1 and movil['enlaceSeToca'] and abs(movil['fija'] - movil['cabecera']['height']) <= 1, f"{movil['cabecera']} {movil['fija']}")
    comprobar('150 % en móvil: la barra inferior, abajo y medida', abs(movil['barra']['bottom'] - movil['pantalla']) <= 1 and abs(movil['barraMedida'] - movil['barra']['height']) <= 1, str(movil['barra']))
    salto = await nav.evaluar(JS_SALTAR_A + '("#contenido button", "end")')
    comprobar('150 % en móvil: lo último queda por encima de la barra inferior', salto['abajo'] <= salto['pantalla'] - salto['barra'], str(salto))
    await nav.pulsar('#abrir-hoja', 400)
    await nav.captura(os.path.join(carpeta, 'texto-150-movil-hoja.png'))
    hoja = await nav.evaluar('(c => ({ ancho: document.documentElement.scrollWidth, interior: c.scrollWidth, visible: c.clientWidth }))(document.querySelector("#cajon"))')
    comprobar('150 % en móvil: la hoja de calendario y tareas no se sale de lado', hoja['ancho'] <= ANCHO_MOVIL and hoja['interior'] <= hoja['visible'], str(hoja))
    await nav.evaluar('document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }))')
    await nav.enviar('Emulation.clearDeviceMetricsOverride')

    # Se deja como estaba: 100 % y sin nada guardado
    await nav.evaluar('localStorage.removeItem("panel-dispositivo:tamanoTexto"); aplicarTamanoTexto(100); document.querySelector("#notificacion").hidden = true')
    await nav.evaluar(f'Promise.all({json.dumps(ids)}.map(id => store.remove("tasks", id))).then(() => {{ location.hash = "#hoy"; window.scrollTo(0, 0); document.querySelector("#contenido").style.minHeight = ""; }})')
    await nav.esperar(600)
    await cerrar_cajon_si_abierto(nav)


# ---------------------------------------------------------------------------
# Anchura del panel lateral (asa en su borde izquierdo, PC)
# ---------------------------------------------------------------------------

ANCHOS_PANEL_PRUEBA = [320, 560]   # Los dos límites
TAMANOS_PANEL_PRUEBA = [100, 150]  # Texto normal y el más grande

# Devuelve el estado del asa y del panel
JS_ASA = '''(() => { const asa = document.querySelector("#asa-cajon"), cajon = document.querySelector("#cajon");
    const a = asa.getBoundingClientRect(), c = cajon.getBoundingClientRect();
    return { rol: asa.getAttribute("role"), orientacion: asa.getAttribute("aria-orientation"), foco: asa.tabIndex,
             minimo: asa.getAttribute("aria-valuemin"), maximo: asa.getAttribute("aria-valuemax"), valor: asa.getAttribute("aria-valuenow"),
             nombre: asa.getAttribute("aria-label"), ancho: Math.round(c.width), x: a.left, bordeCajon: c.left, y: a.top + a.height / 2,
             linea: getComputedStyle(asa, "::before").opacity, se_ve: getComputedStyle(asa).display !== "none",
             guardado: localStorage.getItem("panel-dispositivo:anchoCajon") }; })()'''


async def arrastrar(nav, desde_x, y, hasta_x):
    """Arrastra con el ratón (botón izquierdo) de desde_x a hasta_x, a la altura y, en varios pasos como una persona."""
    await nav.enviar('Input.dispatchMouseEvent', type='mousePressed', x=desde_x, y=y, button='left', buttons=1, clickCount=1)
    for paso in range(1, 6):
        await nav.enviar('Input.dispatchMouseEvent', type='mouseMoved', x=desde_x + (hasta_x - desde_x) * paso / 5, y=y, button='left', buttons=1)
    await nav.enviar('Input.dispatchMouseEvent', type='mouseReleased', x=hasta_x, y=y, button='left', buttons=0, clickCount=1)
    await nav.esperar(300)


async def probar_m01_m02_con_anchura(nav, ancho, tamano):
    """Repite lo esencial de M-01 (panel con desplazamiento propio) y M-02 (cabecera fija) con una anchura y un tamaño de texto."""
    donde = f'panel a {ancho} px y texto al {tamano} %'
    await nav.evaluar(f'aplicarTamanoTexto({tamano}); elegirAnchoCajon({ancho}); window.scrollTo(0, 0); document.querySelector("#cajon").scrollTop = 0')
    await nav.esperar(600)
    estado = await nav.evaluar(JS_ASA)
    comprobar(f'Con {donde}: el panel mide eso y el asa está en su borde', estado['ancho'] == ancho and abs(estado['x'] - estado['bordeCajon']) <= 1, str(estado))
    medidas = 'JSON.parse(JSON.stringify((c => ({ arriba: c.getBoundingClientRect().top, alto: c.getBoundingClientRect().height, tope: parseFloat(getComputedStyle(c).top), pantalla: innerHeight, desplazado: c.scrollTop, maximo: c.scrollHeight - c.clientHeight, pagina: scrollY, anchoPagina: document.documentElement.scrollWidth, ventana: innerWidth }))(document.querySelector("#cajon"))))'
    inicio = await nav.evaluar(medidas)
    comprobar(f'Con {donde}: M-01, el panel acaba justo al final de la pantalla y tiene más contenido que alto',
              inicio['arriba'] >= inicio['tope'] and abs(inicio['arriba'] + inicio['alto'] - inicio['pantalla']) <= 1 and inicio['maximo'] > 0, str(inicio))
    comprobar(f'Con {donde}: sin scroll horizontal', inicio['anchoPagina'] <= inicio['ventana'], str(inicio))
    await rueda(nav, '#cajon', 400)
    tras_rueda = await nav.evaluar(medidas)
    comprobar(f'Con {donde}: M-01, la rueda mueve el panel y no la página', tras_rueda['desplazado'] > 0 and tras_rueda['pagina'] == inicio['pagina'], str(tras_rueda))
    await nav.evaluar('window.scrollTo(0, 800)')
    await nav.esperar(300)
    abajo = await nav.evaluar(JS_PARTES_FIJAS)
    comprobar(f'Con {donde}: M-02, al bajar la barra lateral sigue en su sitio y el panel va de arriba al final de la pantalla',
              abajo['pagina'] > 0 and abajo['cabecera']['top'] == 0 and abajo['enlaceSeToca']
              and abs(abajo['cajon']['top']) <= 1 and abs(abajo['cajon']['bottom'] - abajo['pantalla']) <= 1, str(abajo['cajon']))
    await nav.evaluar('document.querySelector("#contenido").style.minHeight = "3000px"; 0')   # Que la página pueda bajar lo bastante
    salto = await nav.evaluar(JS_SALTAR_A + '("#contenido .tarjeta", "start")')
    await nav.evaluar('document.querySelector("#contenido").style.minHeight = ""; 0')
    comprobar(f'Con {donde}: M-02, saltar a una sección la deja arriba (scroll-padding-top)', abs(salto['arriba'] - (salto['fija'] + 8)) <= 1, str(salto))


async def probar_tema_y_modo(nav):
    """9c: tema y modo de cada dispositivo (localStorage, fuera del Store y la copia); Automático sigue al sistema."""
    JS_ESTADO = '''(() => ({ tema: document.documentElement.dataset.tema, modo: document.documentElement.dataset.modo,
        fondo: getComputedStyle(document.body).backgroundColor,
        guardadoTema: localStorage.getItem("panel-dispositivo:tema"), guardadoModo: localStorage.getItem("panel-dispositivo:modo") }))()'''
    await nav.enviar('Emulation.setEmulatedMedia', features=[{'name': 'prefers-color-scheme', 'value': 'light'}])
    await nav.evaluar('localStorage.removeItem("panel-dispositivo:tema"); localStorage.removeItem("panel-dispositivo:modo"); location.hash = "#ajustes/dispositivo"; location.reload()')
    await nav.esperar(1500)
    por_defecto = await nav.evaluar(JS_ESTADO)
    comprobar('Tema y modo: sin nada guardado, Moderno y el modo del sistema (claro), con los dos atributos',
              por_defecto['tema'] == 'moderno' and por_defecto['modo'] == 'claro', str(por_defecto))
    comprobar('Ajustes: «Tema y modo» con Moderno e Informático y Automático, Claro y Oscuro',
              await nav.evaluar('[...document.querySelectorAll("input[name=tema]")].map(e => e.value).join()') == 'moderno,informatico'
              and await nav.evaluar('[...document.querySelectorAll("input[name=modo]")].map(e => e.value).join()') == 'automatico,claro,oscuro'
              and await nav.evaluar('document.querySelector("input[name=tema]:checked").value') == 'moderno'
              and await nav.evaluar('document.querySelector("input[name=modo]:checked").value') == 'automatico')
    comprobar('Ajustes: las opciones de tema y modo miden al menos 44 px',
              await nav.evaluar('[...document.querySelectorAll("input[name=tema] + span, input[name=modo] + span")].every(s => s.getBoundingClientRect().height >= 44)'))
    fondo_claro = por_defecto['fondo']

    # Automático sigue al sistema y reacciona si cambia
    await nav.enviar('Emulation.setEmulatedMedia', features=[{'name': 'prefers-color-scheme', 'value': 'dark'}])
    await nav.esperar(300)
    oscuro = await nav.evaluar(JS_ESTADO)
    comprobar('Automático: si el sistema pasa a oscuro, data-modo=oscuro y el fondo cambia',
              oscuro['modo'] == 'oscuro' and oscuro['fondo'] != fondo_claro, f'{oscuro} {fondo_claro}')

    # Elegir modo y tema: cambian los atributos y el fondo, y se guardan en el dispositivo
    await nav.evaluar('document.querySelector("input[name=modo][value=claro]").click()')
    await nav.esperar(300)
    claro = await nav.evaluar(JS_ESTADO)
    comprobar('Modo Claro con el sistema en oscuro: data-modo=claro, fondo claro y guardado',
              claro['modo'] == 'claro' and claro['fondo'] == fondo_claro and claro['guardadoModo'] == 'claro', str(claro))
    await nav.enviar('Emulation.setEmulatedMedia', features=[{'name': 'prefers-color-scheme', 'value': 'light'}])
    await nav.evaluar('document.querySelector("input[name=modo][value=oscuro]").click()')
    await nav.esperar(300)
    forzado = await nav.evaluar(JS_ESTADO)
    comprobar('Modo Oscuro con el sistema en claro: manda lo elegido', forzado['modo'] == 'oscuro' and forzado['fondo'] != fondo_claro, str(forzado))
    await nav.evaluar('document.querySelector("input[name=tema][value=informatico]").click()')
    await nav.esperar(300)
    informatico = await nav.evaluar(JS_ESTADO)
    comprobar('Tema Informático: data-tema cambia, el modo se mantiene y el fondo es otro',
              informatico['tema'] == 'informatico' and informatico['modo'] == 'oscuro' and informatico['fondo'] != forzado['fondo']
              and informatico['guardadoTema'] == 'informatico', str(informatico))

    # Es de este dispositivo: ni Store ni copia; sobrevive a recargar
    comprobar('Claves fuera del Store (no empiezan por «panel:»)',
              not await nav.evaluar('"panel-dispositivo:tema".startsWith(PREFIJO_CLAVES) || "panel-dispositivo:modo".startsWith(PREFIJO_CLAVES)'))
    datos = await nav.evaluar('leerTodasLasColecciones().then(c => JSON.stringify(c))')
    comprobar('Tema y modo no van en la base compartida ni en la copia', 'informatico' not in datos and 'oscuro' not in datos)
    await nav.evaluar('location.reload()')
    await nav.esperar(1500)
    recargado = await nav.evaluar(JS_ESTADO)
    comprobar('Al recargar siguen: Informático y oscuro', recargado['tema'] == 'informatico' and recargado['modo'] == 'oscuro', str(recargado))

    # Valores guardados no válidos -> por defecto
    await nav.evaluar('localStorage.setItem("panel-dispositivo:tema", "neon"); localStorage.setItem("panel-dispositivo:modo", "sepia"); location.reload()')
    await nav.esperar(1500)
    invalido = await nav.evaluar(JS_ESTADO)
    comprobar('Valores guardados no válidos: Moderno y Automático (sistema en claro)', invalido['tema'] == 'moderno' and invalido['modo'] == 'claro', str(invalido))

    # Se deja como estaba
    await nav.evaluar('localStorage.removeItem("panel-dispositivo:tema"); localStorage.removeItem("panel-dispositivo:modo"); location.hash = "#hoy"; location.reload()')
    await nav.enviar('Emulation.setEmulatedMedia', features=[])
    await nav.esperar(1500)


async def probar_animaciones_de_entrada(nav):
    """9d: franja, prefijo y punto de sección por tema; las tarjetas y las barras entran una vez al cambiar de página
    y, con prefers-reduced-motion, no se anima nada y las barras tienen su tamaño final desde el primer momento;
    el tema y el modo guardados se aplican antes de que haya <body> (sin parpadeo)."""
    # Una barra de prueba dentro de la primera tarjeta, y se reinicia la entrada como si se hubiera cambiado de página
    JS_REINICIAR = '''(() => {
        const contenido = document.querySelector("#contenido");
        const tarjeta = contenido.querySelector(".tarjeta");
        if (!tarjeta.querySelector("#barra-prueba")) tarjeta.insertAdjacentHTML("beforeend",
            '<div class="barra-avance" id="barra-prueba"><span style="width:50%"></span></div>');
        contenido.classList.remove("entrando"); void contenido.offsetWidth; contenido.classList.add("entrando");
    })()'''
    JS_ESTADO = '''(() => {
        const tarjeta = document.querySelector("#contenido .tarjeta"), relleno = document.querySelector("#barra-prueba > span");
        return { animacionesTarjeta: tarjeta.getAnimations().filter((a) => a.playState === "running").length, opacidad: getComputedStyle(tarjeta).opacity,
                 animacionesBarra: relleno.getAnimations().filter((a) => a.playState === "running").length, transformBarra: getComputedStyle(relleno).transform,
                 anchoBarra: Math.round(relleno.getBoundingClientRect().width / relleno.parentElement.getBoundingClientRect().width * 100) };
    })()'''
    await nav.evaluar('localStorage.removeItem("panel-dispositivo:tema"); localStorage.removeItem("panel-dispositivo:modo"); location.hash = "#hoy"; location.reload()')
    await nav.esperar(1500)

    # Cambiar de página pone la clase de entrada, la página (color de sección) y el turno de cada tarjeta
    await nav.evaluar('location.hash = "#estudios"')
    await nav.esperar(700)
    entrada = await nav.evaluar('(() => { const c = document.querySelector("#contenido"); return { clase: c.classList.contains("entrando"), pagina: c.dataset.pagina, turnos: [...c.querySelectorAll(".tarjeta")].map(t => t.style.getPropertyValue("--n")).join() }; })()')
    comprobar('Entrada: al cambiar de página, #contenido lleva «entrando», data-pagina y un turno --n creciente por tarjeta',
              entrada['clase'] and entrada['pagina'] == 'estudios' and entrada['turnos'].startswith('0,1'), str(entrada))
    franja = await nav.evaluar('getComputedStyle(document.querySelector("#contenido .tarjeta"), "::before").height')
    comprobar('Moderno: franja de 4 px arriba de la tarjeta, con punto de sección y sin prefijo',
              franja == '4px' and await nav.evaluar('getComputedStyle(document.querySelector("#contenido .tarjeta h2"), "::after").display') == 'inline-block'
              and await nav.evaluar('getComputedStyle(document.querySelector("#contenido .tarjeta h2"), "::before").content') in ('""', 'none', 'normal'), franja)
    colores = await nav.evaluar('(() => { const sec = document.createElement("i"); sec.style.color = "var(--sec-estudios)"; document.body.append(sec); const esperado = getComputedStyle(sec).color; sec.remove(); return [getComputedStyle(document.querySelector("#contenido .tarjeta"), "::before").backgroundColor, esperado]; })()')
    comprobar('La franja usa el color de sección de la página (Estudios)', colores[0] == colores[1], str(colores))
    comprobar('Menú: la página activa lleva el color de su sección en la barra lateral (a la izquierda en PC)',
              await nav.evaluar('getComputedStyle(document.querySelector(".menu-principal a[aria-current]")).borderLeftColor') == colores[1])

    # Sin emular nada: las barras parten de tamaño 0 y llegan al final; las tarjetas parten transparentes
    await nav.evaluar(JS_REINICIAR)
    inicio = await nav.evaluar(JS_ESTADO)
    comprobar('Animación: al empezar, la barra tiene tamaño 0 y la tarjeta (primera) está en marcha',
              inicio['animacionesBarra'] == 1 and inicio['transformBarra'].startswith('matrix(0,') and inicio['animacionesTarjeta'] == 1, str(inicio))
    await nav.esperar(2500)
    final = await nav.evaluar(JS_ESTADO)
    comprobar('Animación: al terminar, la barra mide su 50 % y la tarjeta es opaca, sin animaciones activas',
              final['anchoBarra'] == 50 and final['transformBarra'] in ('none', 'matrix(1, 0, 0, 1, 0, 0)') and final['opacidad'] == '1' and final['animacionesBarra'] == 0, str(final))
    # Un repintado en la misma página no repite la entrada
    await nav.evaluar('pintarPagina()')
    await nav.esperar(500)
    comprobar('Animación: repintar la misma página no la repite (sin «entrando»)',
              not await nav.evaluar('document.querySelector("#contenido").classList.contains("entrando")'))

    # Informático: sin franja, prefijo «> » en el título y sin punto
    await nav.evaluar('document.documentElement.dataset.tema = "informatico"')
    informatico = await nav.evaluar('(() => { const t = document.querySelector("#contenido .tarjeta"); return [getComputedStyle(t, "::before").height, getComputedStyle(t.querySelector("h2"), "::before").content, getComputedStyle(t.querySelector("h2"), "::after").display]; })()')
    comprobar('Informático: sin franja, prefijo «> » en el título y sin punto', informatico == ['0px', '"> "', 'none'], str(informatico))
    await nav.evaluar('document.documentElement.dataset.tema = "moderno"')

    # Con prefers-reduced-motion: nada se anima y la barra está completa desde el primer momento
    await nav.enviar('Emulation.setEmulatedMedia', features=[{'name': 'prefers-reduced-motion', 'value': 'reduce'}])
    await nav.evaluar(JS_REINICIAR)
    sin_movimiento = await nav.evaluar(JS_ESTADO)
    comprobar('Reduced-motion: sin animaciones, la barra mide ya su 50 % y la tarjeta es opaca desde el primer momento',
              sin_movimiento['animacionesBarra'] == 0 and sin_movimiento['animacionesTarjeta'] == 0 and sin_movimiento['anchoBarra'] == 50
              and sin_movimiento['transformBarra'] == 'none' and sin_movimiento['opacidad'] == '1', str(sin_movimiento))
    await nav.enviar('Emulation.setEmulatedMedia', features=[])

    # Sin parpadeo: con tema y modo guardados, los atributos se ponen cuando aún no hay <body> (script del <head>)
    guion = await nav.enviar('Page.addScriptToEvaluateOnNewDocument', source='''(() => { new MutationObserver((cambios, observador) => {
        window.__atributosAntesDelBody = document.body === null && document.documentElement.dataset.tema + "/" + document.documentElement.dataset.modo;
        observador.disconnect(); }).observe(document, { attributes: true, subtree: true }); })()''')
    await nav.evaluar('localStorage.setItem("panel-dispositivo:tema", "informatico"); localStorage.setItem("panel-dispositivo:modo", "oscuro"); location.reload()')
    await nav.esperar(1500)
    antes_del_body = await nav.evaluar('window.__atributosAntesDelBody')
    await nav.enviar('Page.removeScriptToEvaluateOnNewDocument', identifier=guion['identifier'])
    comprobar('Sin parpadeo: tema y modo guardados ya están puestos antes de que exista el <body>', antes_del_body == 'informatico/oscuro', str(antes_del_body))
    await nav.evaluar('localStorage.removeItem("panel-dispositivo:tema"); localStorage.removeItem("panel-dispositivo:modo"); location.hash = "#hoy"; location.reload()')
    await nav.esperar(1500)


async def probar_ancho_panel(nav, carpeta):
    ids = await preparar_cajon_largo(nav)
    estado = await nav.evaluar(JS_ASA)
    comprobar('Asa del panel: separador vertical con foco y su valor (320–560 px, ahora 360)',
              {k: estado[k] for k in ['rol', 'orientacion', 'foco', 'minimo', 'maximo', 'valor', 'ancho']}
              == {'rol': 'separator', 'orientacion': 'vertical', 'foco': 0, 'minimo': '320', 'maximo': '560', 'valor': '360', 'ancho': 360}
              and estado['nombre'], str(estado))
    comprobar('Asa del panel: en su borde izquierdo y, sin el cursor encima, no se ve la línea', abs(estado['x'] - estado['bordeCajon']) <= 1 and estado['linea'] == '0', str(estado))
    await nav.enviar('Input.dispatchMouseEvent', type='mouseMoved', x=estado['x'], y=estado['y'])
    await nav.esperar(400)
    comprobar('Asa del panel: al pasar el cursor aparece', (await nav.evaluar(JS_ASA))['linea'] == '1')

    # Con el ratón
    await arrastrar(nav, estado['x'], estado['y'], estado['x'] - 100)
    arrastrado = await nav.evaluar(JS_ASA)
    comprobar('Arrastrar el asa 100 px a la izquierda: el panel pasa a 460 px y se guarda', arrastrado['ancho'] == 460 and arrastrado['valor'] == '460' and arrastrado['guardado'] == '460', str(arrastrado))
    await arrastrar(nav, arrastrado['x'], arrastrado['y'], 10)
    comprobar('Arrastrar mucho a la izquierda: se para en 560 px', (await nav.evaluar(JS_ASA))['ancho'] == 560)
    tope = await nav.evaluar(JS_ASA)
    await arrastrar(nav, tope['x'], tope['y'], ANCHO_ESCRITORIO - 5)
    comprobar('Arrastrar mucho a la derecha: se para en 320 px', (await nav.evaluar(JS_ASA))['ancho'] == 320)

    # Con el teclado (rol separator: flechas, Inicio y Fin)
    await nav.evaluar('document.querySelector("#asa-cajon").focus()')
    pagina = await nav.evaluar('scrollY')
    vistos = []
    for tecla, codigo in [('ArrowLeft', 37), ('ArrowLeft', 37), ('End', 35), ('ArrowLeft', 37), ('ArrowRight', 39), ('Home', 36), ('ArrowRight', 39)]:
        await pulsar_tecla(nav, tecla, codigo)
        vistos.append((await nav.evaluar(JS_ASA))['ancho'])
    comprobar('Teclado: ← ensancha de 16 en 16, Fin = 560, → estrecha, Inicio = 320, y no pasa de los límites',
              vistos == [336, 352, 560, 560, 544, 320, 320], str(vistos))
    comprobar('Teclado: las flechas en el asa no mueven la página', await nav.evaluar('scrollY') == pagina)

    # Es de este dispositivo: localStorage del navegador, no la base compartida ni la copia
    await pulsar_tecla(nav, 'End', 35)
    comprobar('Anchura: se guarda en el navegador (clave fuera del Store)', (await nav.evaluar(JS_ASA))['guardado'] == '560'
              and not await nav.evaluar('"panel-dispositivo:anchoCajon".startsWith(PREFIJO_CLAVES)'))
    datos = await nav.evaluar('leerTodasLasColecciones().then(c => JSON.stringify(c))')
    comprobar('Anchura: no va en la base compartida ni en la copia de seguridad', 'anchocajon' not in datos.lower() and '"560"' not in datos)
    await nav.evaluar('location.reload()')
    await nav.esperar(1500)
    if await nav.evaluar('document.querySelector("#cajon").hidden'):
        await nav.pulsar('#pestana-cajon', 400)
    comprobar('Al volver a abrir el panel, sigue a 560 px', (await nav.evaluar(JS_ASA))['ancho'] == 560)
    await nav.evaluar('localStorage.setItem("panel-dispositivo:anchoCajon", "9999"); location.reload()')
    await nav.esperar(1500)
    if await nav.evaluar('document.querySelector("#cajon").hidden'):
        await nav.pulsar('#pestana-cajon', 400)
    comprobar('Una anchura guardada rara se ignora (360 px)', (await nav.evaluar(JS_ASA))['ancho'] == 360)
    await nav.evaluar('document.querySelector("#filtros-pendientes .boton-filtro").click()')
    await nav.esperar(400)

    # M-01 y M-02 siguen bien con cualquier anchura y con el texto grande
    for ancho in ANCHOS_PANEL_PRUEBA:
        for tamano in TAMANOS_PANEL_PRUEBA:
            await probar_m01_m02_con_anchura(nav, ancho, tamano)
    await nav.evaluar('window.scrollTo(0, 0)')
    await nav.captura(os.path.join(carpeta, 'panel-560-texto-150.png'))

    # En móvil no hay asa y la hoja inferior va a todo lo ancho, sea cual sea la anchura guardada
    await nav.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
    await nav.esperar(500)
    await nav.pulsar('#abrir-hoja', 400)
    movil = await nav.evaluar('({ asa: getComputedStyle(document.querySelector("#asa-cajon")).display, ancho: document.querySelector("#cajon").getBoundingClientRect().width, pagina: document.documentElement.scrollWidth })')
    comprobar('Móvil: sin asa y la hoja inferior a todo lo ancho, sin scroll horizontal',
              movil['asa'] == 'none' and movil['ancho'] == ANCHO_MOVIL and movil['pagina'] <= ANCHO_MOVIL, str(movil))
    await nav.evaluar('document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }))')
    await nav.enviar('Emulation.clearDeviceMetricsOverride')
    await nav.esperar(400)

    # Se deja como estaba: texto normal, anchura normal y sin las tareas de la prueba
    await nav.evaluar('elegirTamanoTexto(100); localStorage.removeItem("panel-dispositivo:anchoCajon"); aplicarAnchoCajon(ANCHO_CAJON_NORMAL); '
                      'document.querySelector("#notificacion").hidden = true')
    await nav.evaluar(f'Promise.all({json.dumps(ids)}.map(id => store.remove("tasks", id))).then(() => {{ window.scrollTo(0, 0); document.querySelector("#contenido").style.minHeight = ""; }})')
    await nav.esperar(500)
    await cerrar_cajon_si_abierto(nav)


# ---------------------------------------------------------------------------
# Cabecera: «Mi panel» como título y las cuatro secciones con marco
# ---------------------------------------------------------------------------

# Devuelve cómo se ven «Mi panel», los cuatro enlaces de las secciones y los colores de acento (en rgb)
JS_ESTILO_MENU = '''(() => {
    const color = (variable) => { const e = document.createElement("span"); e.style.color = `var(${variable})`; document.body.append(e);
        const valor = getComputedStyle(e).color; e.remove(); return valor; };
    const marca = getComputedStyle(document.querySelector(".marca"));
    const enlaces = [...document.querySelectorAll(".menu-principal a")].map(a => { const e = getComputedStyle(a), r = a.getBoundingClientRect();
        return { pagina: a.dataset.pagina, activo: a.getAttribute("aria-current") === "page", color: e.color, fondo: e.backgroundColor,
                 borde: [e.borderTopWidth, e.borderRightWidth, e.borderBottomWidth, e.borderLeftWidth, e.borderTopStyle].join(" "),
                 colorBorde: e.borderTopColor, colorBordeIzq: e.borderLeftColor, radio: parseFloat(e.borderTopLeftRadius), alto: r.height, peso: Number(e.fontWeight),
                 letra: parseFloat(e.fontSize) }; });
    return { marca: { peso: Number(marca.fontWeight), color: marca.color, letra: parseFloat(marca.fontSize) }, enlaces,
             acentos: ["--naranja", "--naranja-texto", "--naranja-suave", "--naranja-borde", "--azul", "--azul-texto", "--azul-suave",
                       "--azul-borde", "--verde", "--verde-texto", "--verde-suave", "--verde-borde"].map(color) };
})()'''
TRANSPARENTE = 'rgba(0, 0, 0, 0)'


async def comprobar_estilo_menu(nav, donde):
    estilo = await nav.evaluar(JS_ESTILO_MENU)
    marca, enlaces = estilo['marca'], estilo['enlaces']
    comprobar(f'{donde}: «Mi panel» es el título (más peso, más grande y de otro color que las secciones no activas; la activa usa el color del texto)',
              marca['peso'] >= 700 and all(marca['letra'] > e['letra'] and (e['activo'] or marca['color'] != e['color']) for e in enlaces), str(marca))
    movil = 'móvil' in donde.lower()
    # PC: barra lateral (marca de color a la izquierda de la activa, esquinas redondeadas); móvil: barra de abajo (marca arriba, sin esquinas)
    comprobar(f'{donde}: las cuatro secciones con el mismo estilo (las no activas, idénticas)',
              len(enlaces) == 4 and len({(e['borde'], e['radio'], e['colorBorde']) for e in enlaces if not e['activo']}) == 1
              and (movil or all(e['radio'] > 0 for e in enlaces)), str(enlaces))
    activos = [e for e in enlaces if e['activo']]
    marca_activa = (lambda e: e['colorBorde']) if movil else (lambda e: e['colorBordeIzq'])
    comprobar(f'{donde}: la sección activa se marca ({"con la barra de color de arriba" if movil else "rellena y con la barra de color a la izquierda"}) y va en negrita; las demás, sin relleno ni barra',
              len(activos) == 1 and marca_activa(activos[0]) != TRANSPARENTE and (movil or activos[0]['fondo'] != TRANSPARENTE) and activos[0]['peso'] >= 600
              and all(e['fondo'] == TRANSPARENTE and marca_activa(e) == TRANSPARENTE for e in enlaces if not e['activo']), str(enlaces))
    comprobar(f'{donde}: las secciones miden al menos {TOQUE_MINIMO_PX} px de alto', all(e['alto'] >= TOQUE_MINIMO_PX for e in enlaces), str([e['alto'] for e in enlaces]))
    usados = {color for e in enlaces for color in (e['color'], e['fondo'], e['colorBorde'], e['colorBordeIzq'])}
    comprobar(f'{donde}: la navegación no usa naranja, azul ni verde', not usados & set(estilo['acentos']), str(usados))


async def probar_estilo_cabecera(nav):
    await nav.evaluar('location.hash = "#estudios"')
    await nav.esperar(600)
    await comprobar_estilo_menu(nav, 'Cabecera en PC')
    comprobar('Cabecera: la activa sigue a la página (Estudios)', await nav.evaluar('document.querySelector(".menu-principal [aria-current=page]").dataset.pagina') == 'estudios')
    await nav.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
    for tamano in TAMANOS_PANEL_PRUEBA:
        await nav.evaluar(f'aplicarTamanoTexto({tamano})')
        await nav.esperar(500)
        await comprobar_estilo_menu(nav, f'Cabecera en móvil, texto al {tamano} %')
        ancho = await nav.evaluar('document.documentElement.scrollWidth')
        comprobar(f'Cabecera en móvil, texto al {tamano} %: sin scroll horizontal', ancho <= ANCHO_MOVIL, str(ancho))
    await nav.evaluar('aplicarTamanoTexto(leerTamanoTexto()); location.hash = "#hoy"')
    await nav.enviar('Emulation.clearDeviceMetricsOverride')
    await nav.esperar(500)


# ---------------------------------------------------------------------------
# Navegación (7c): barra lateral en PC; barra superior (Sincronizar, Copia, cajón, «Más») y barra de páginas abajo en móvil.
# Sustituye a la prueba de «cabecera en dos filas» y a la de «Ajustes a todos los anchos», que describían la cabecera anterior.
# ---------------------------------------------------------------------------

TAMANOS_CABECERA_PRUEBA = [85, 100, 150]
ANCHOS_AJUSTES_PRUEBA = [1280, 1024, 800, 640, 390]
ANCHO_MAXIMO_MOVIL = 760  # El de la regla @media de 99-movil.css

# Devuelve dónde están las partes de la navegación y si lo que debe poder pulsarse se puede pulsar
JS_NAVEGACION = '''JSON.parse(JSON.stringify((() => {
    const caja = (selector) => document.querySelector(selector).getBoundingClientRect();
    const seToca = (selector) => { const r = caja(selector), e = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
        return !!e && !!e.closest(selector); };
    const dentro = (selector) => !!document.querySelector(".cabecera " + selector);
    return { pagina: scrollY, ventana: document.documentElement.clientWidth, alto: innerHeight, ancho: document.documentElement.scrollWidth,
             cabecera: caja(".cabecera"), menu: caja(".menu-principal"), marca: caja(".marca"),
             sync: caja("#boton-sincronizar"), copia: caja("#menu-copia > summary"), tamano: caja(".tamano-texto"),
             todoEnLaBarra: dentro("#estado-sync") && dentro("#menu-copia") && dentro("#enlace-ajustes") && dentro(".tamano-texto"),
             sinEnlaces: !document.querySelector("#menu-enlaces"),
             tocables: ["#boton-sincronizar", "#menu-copia > summary"].every(seToca) } ;
})()))'''


async def probar_cabecera_dos_filas(nav, carpeta):
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(600)
    for vista in ['PC', 'Móvil']:
        if vista == 'Móvil':
            await nav.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
        for tamano in TAMANOS_CABECERA_PRUEBA:
            donde = f'{vista}, texto al {tamano} %'
            await nav.evaluar(f'aplicarTamanoTexto({tamano}); window.scrollTo(0, 0)')
            await nav.esperar(600)
            arriba = await nav.evaluar(JS_NAVEGACION)
            comprobar(f'{donde}: Sincronizar, copia, Ajustes y A− A+ están en la navegación; el menú «Enlaces» ya no', arriba['todoEnLaBarra'] and arriba['sinEnlaces'])
            comprobar(f'{donde}: Sincronizar y Copia de seguridad siempre a la vista y se pueden pulsar, con {TOQUE_MINIMO_PX} px de toque',
                      arriba['tocables'] and arriba['sync']['height'] >= TOQUE_MINIMO_PX - 0.5 and arriba['copia']['height'] >= TOQUE_MINIMO_PX - 0.5
                      and arriba['sync']['top'] >= 0 and arriba['sync']['bottom'] <= arriba['alto'], str(arriba['sync']))
            if vista == 'Móvil':
                comprobar(f'{donde}: Sincronizar y Copia en la barra superior, a la derecha de la marca, y las páginas abajo',
                          arriba['sync']['top'] >= arriba['cabecera']['top'] and arriba['copia']['bottom'] <= arriba['cabecera']['bottom']
                          and arriba['sync']['left'] >= arriba['marca']['right'] and arriba['menu']['bottom'] >= arriba['alto'] - 1, f"{arriba['sync']} {arriba['menu']}")
            else:
                comprobar(f'{donde}: la barra lateral mide 208 px y A− A+ están dentro de ella',
                          arriba['cabecera']['width'] == 208 and arriba['tamano']['right'] <= arriba['cabecera']['right'] and arriba['tamano']['left'] >= 0, str(arriba['tamano']))
            comprobar(f'{donde}: sin scroll horizontal', arriba['ancho'] <= arriba['ventana'], str(arriba['ancho']))
            await nav.evaluar('window.scrollTo(0, 700)')
            await nav.esperar(300)
            abajo = await nav.evaluar(JS_NAVEGACION)
            comprobar(f'{donde}: al bajar, la navegación se queda a la vista (Sincronizar y Copia se pueden pulsar)',
                      abajo['pagina'] > 0 and abs(abajo['cabecera']['top']) <= 1 and abajo['tocables'], f"{abajo['cabecera']} {abajo['sync']}")
            if tamano == TAMANOS_CABECERA_PRUEBA[-1]:
                await nav.evaluar('window.scrollTo(0, 0)')
                await nav.captura(os.path.join(carpeta, f'navegacion-{vista.lower()}-{tamano}.png'))
    await nav.evaluar('aplicarTamanoTexto(leerTamanoTexto()); window.scrollTo(0, 0)')
    await nav.enviar('Emulation.clearDeviceMetricsOverride')
    await nav.esperar(500)


# Devuelve si Ajustes se ve, se puede pulsar y cabe en la pantalla, sin scroll horizontal (en móvil, tras abrir «Más»)
JS_AJUSTES_VISIBLE = '''JSON.parse(JSON.stringify((() => {
    const enlace = document.querySelector("#enlace-ajustes"), r = enlace.getBoundingClientRect();
    const tocado = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
    return { ventana: document.documentElement.clientWidth, ancho: document.documentElement.scrollWidth, boton: r,
             enPanel: enlace.parentElement.matches(".cabecera .panel-mas") && enlace.nextElementSibling.matches(".tamano-texto"),
             seToca: !!tocado && !!tocado.closest("#enlace-ajustes") };
})()))'''


async def probar_ajustes_a_todos_los_anchos(nav, carpeta):
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(600)
    for ancho in ANCHOS_AJUSTES_PRUEBA:
        movil = ancho <= ANCHO_MAXIMO_MOVIL
        await nav.enviar('Emulation.setDeviceMetricsOverride', width=ancho, height=ALTO_MOVIL if movil else ALTO_ESCRITORIO,
                         deviceScaleFactor=2 if movil else 1, mobile=movil)
        for tamano in TAMANOS_CABECERA_PRUEBA:
            await nav.evaluar(f'aplicarTamanoTexto({tamano}); window.scrollTo(0, 0); mostrarMenuMas(false)')
            await nav.esperar(400)
            if movil:
                await nav.pulsar('#boton-mas', 300)
            datos = await nav.evaluar(JS_AJUSTES_VISIBLE)
            boton = datos['boton']
            comprobar(f'Ajustes a {ancho} px, texto al {tamano} %: se ve{" tras «Más»" if movil else " en la barra lateral"}, junto a A− A+, y se puede pulsar',
                      datos['enPanel'] and datos['seToca'] and boton['height'] >= TOQUE_MINIMO_PX - 0.5 and boton['left'] >= 0
                      and boton['right'] <= datos['ventana'], str(boton))
            comprobar(f'Ajustes a {ancho} px, texto al {tamano} %: sin scroll horizontal', datos['ancho'] <= datos['ventana'], f"{datos['ancho']} {datos['ventana']}")
            if movil:
                await nav.evaluar('mostrarMenuMas(false)')
        if ancho == ANCHOS_AJUSTES_PRUEBA[-1]:
            await nav.captura(os.path.join(carpeta, f'navegacion-ajustes-{ancho}-{tamano}.png'))
    await nav.evaluar('aplicarTamanoTexto(leerTamanoTexto()); window.scrollTo(0, 0)')
    await nav.enviar('Emulation.clearDeviceMetricsOverride')
    await nav.esperar(500)


async def probar_mejoras_interfaz(nav, carpeta):
    await probar_panel_lateral(nav, carpeta)
    await probar_cabecera_fija(nav, carpeta)
    await probar_ultima_copia_en_claude(nav)
    await probar_copia_con_resumen(nav)
    await probar_barra_espera_descarga(nav)
    await probar_tamano_texto(nav, carpeta)
    await probar_tema_y_modo(nav)
    await probar_subpestanas(nav)
    await probar_subpestana_activa_visible_en_movil(nav)
    await probar_detalle_y_salto_entre_subpestanas(nav)
    await probar_animaciones_de_entrada(nav)
    await probar_ancho_panel(nav, carpeta)
    await probar_estilo_cabecera(nav)
    await probar_cabecera_dos_filas(nav, carpeta)
    await probar_ajustes_a_todos_los_anchos(nav, carpeta)


async def probar_movil(nav, carpeta):
    await nav.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
    await nav.evaluar('location.hash = "#hoy"; location.reload()')
    await nav.esperar(1500)
    comprobar('Móvil: botones de icono con nombre y title', await nav.evaluar('["#boton-sincronizar", "#menu-copia summary"].every(q => { const e = document.querySelector(q); return e.getAttribute("aria-label") && e.title; })'))
    comprobar('Móvil: estado de la fuente con texto accesible', await nav.evaluar('getComputedStyle(document.querySelector("#texto-sync")).display') != 'none' and await nav.evaluar('document.querySelector("#estado-sync").title') == 'Excel sin conectar')
    ancho = await nav.evaluar('document.documentElement.scrollWidth')
    comprobar('Móvil: sin scroll horizontal', ancho <= ANCHO_MOVIL, str(ancho))
    comprobar('Móvil: hoja cerrada al entrar', await nav.evaluar('document.querySelector("#cajon").hidden'))
    pequenos = await nav.evaluar(f'[...document.querySelectorAll("button, summary, .menu-principal a")].filter(e => e.offsetParent).map(e => e.getBoundingClientRect().height).filter(h => h < {TOQUE_MINIMO_PX}).length')
    comprobar(f'Móvil: objetivos táctiles ≥ {TOQUE_MINIMO_PX} px', pequenos == 0, f'{pequenos} pequeños')
    await nav.captura(os.path.join(carpeta, 'hoy-movil.png'))
    await nav.pulsar('main [data-accion=nueva-tarea]')
    comprobar('Móvil: «Añadir tarea» abre la hoja con el foco en el título',
              await nav.evaluar('!document.querySelector("#cajon").hidden && document.activeElement.id') == 'nueva-titulo')
    filas_pequenas = await nav.evaluar(f'[...document.querySelectorAll("#cajon .casilla, #opciones-categoria span")].filter(e => e.offsetParent).filter(e => e.getBoundingClientRect().height < {TOQUE_MINIMO_PX}).length')
    comprobar(f'Móvil: casillas y categorías ≥ {TOQUE_MINIMO_PX} px', filas_pequenas == 0, f'{filas_pequenas} pequeñas')
    await nav.captura(os.path.join(carpeta, 'hoy-movil-hoja.png'))
    await nav.evaluar('document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }))')
    await nav.esperar(200)
    comprobar('Móvil: Escape cierra la hoja', await nav.evaluar('document.querySelector("#cajon").hidden'))
    await nav.enviar('Emulation.clearDeviceMetricsOverride')


async def probar_aviso_no_tapa_el_final(nav):
    """El aviso fijo «Deshacer» deja sitio abajo: al llegar al final, la última fila queda por encima de él."""
    js_hueco = '''(() => {
        window.scrollTo(0, document.documentElement.scrollHeight);
        const hijos = [...document.querySelector("main").children].filter(e => e.offsetParent);
        const ultimo = hijos[hijos.length - 1].getBoundingClientRect().bottom;
        return Math.round(document.querySelector("#notificacion").getBoundingClientRect().top - ultimo);
    })()'''
    for nombre, ancho, alto, movil in (('1280 px', 1280, 800, False), (f'{ANCHO_MOVIL} px', ANCHO_MOVIL, ALTO_MOVIL, True)):
        await nav.enviar('Emulation.setDeviceMetricsOverride', width=ancho, height=alto, deviceScaleFactor=1, mobile=movil)
        await nav.evaluar('location.hash = "#hoy"; window.scrollTo(0, 0)')
        await nav.esperar(500)
        # Con atencion el aviso no se cierra solo durante la medición
        await nav.evaluar('mostrarNotificacion("Tarea marcada como hecha", { texto: "Deshacer", alPulsar() {} }, { atencion: true }); 0')
        await nav.esperar(300)
        hueco = await nav.evaluar(js_hueco)
        comprobar(f'Aviso abierto ({nombre}): la última fila no queda tapada', hueco >= 0, f'hueco {hueco} px')
        await nav.evaluar('cerrarNotificacion(); 0')
        await nav.esperar(200)
        comprobar(f'Aviso cerrado ({nombre}): el hueco extra desaparece', await nav.evaluar('document.documentElement.style.getPropertyValue("--alto-notificacion")') == '0px')
        await nav.enviar('Emulation.clearDeviceMetricsOverride')


async def probar_barra_sincronizacion_no_tapa_el_final(nav):
    """La barra de progreso (sola, y con el aviso encima) deja sitio abajo: la última fila de main queda por encima."""
    js_hueco = '''(() => {
        window.scrollTo(0, document.documentElement.scrollHeight);
        const hijos = [...document.querySelector("main").children].filter(e => e.offsetParent);
        const ultimo = hijos[hijos.length - 1].getBoundingClientRect().bottom;
        const arriba = ["#barra-sincronizacion", "#notificacion"].map(id => document.querySelector(id)).filter(e => e && !e.hidden)
            .map(e => e.getBoundingClientRect().top);
        return Math.round(Math.min(...arriba) - ultimo);
    })()'''
    for nombre, ancho, alto, movil in (('1280 px', 1280, 800, False), (f'{ANCHO_MOVIL} px', ANCHO_MOVIL, ALTO_MOVIL, True)):
        await nav.enviar('Emulation.setDeviceMetricsOverride', width=ancho, height=alto, deviceScaleFactor=1, mobile=movil)
        await nav.evaluar('location.hash = "#hoy"; window.scrollTo(0, 0)')
        await nav.esperar(500)
        # La barra se enseña a mano (sin lanzar una lectura); el aviso, con atencion para que no se cierre solo
        await nav.evaluar('document.querySelector("#barra-sincronizacion").hidden = false; medirBarraSincronizacion(); 0')
        await nav.esperar(200)
        comprobar(f'Barra visible ({nombre}): la última fila no queda tapada', await nav.evaluar(js_hueco) >= 0)
        await nav.evaluar('mostrarNotificacion("Tarea marcada como hecha", { texto: "Deshacer", alPulsar() {} }, { atencion: true }); 0')
        await nav.esperar(300)
        comprobar(f'Barra y aviso a la vez ({nombre}): la última fila no queda tapada', await nav.evaluar(js_hueco) >= 0)
        await nav.evaluar('cerrarNotificacion(); ocultarBarraSincronizacion(); 0')
        await nav.esperar(200)
        comprobar(f'Barra cerrada ({nombre}): el hueco extra desaparece',
                  await nav.evaluar('document.documentElement.style.getPropertyValue("--alto-barra-sincronizacion")') == '0px')
        await nav.enviar('Emulation.clearDeviceMetricsOverride')


async def probar_tarjetas_hoy_ancho_movil(nav):
    """En móvil las tarjetas de la rejilla de Hoy ocupan todo el ancho del contenedor."""
    await nav.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL, height=ALTO_MOVIL, deviceScaleFactor=1, mobile=True)
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(600)
    anchos = await nav.evaluar('''(() => { const rejilla = document.querySelector(".rejilla-hoy");
        return { rejilla: rejilla.clientWidth, tarjetas: [...rejilla.children].filter(e => e.offsetParent).map(e => Math.round(e.getBoundingClientRect().width)) }; })()''')
    comprobar(f'Hoy a {ANCHO_MOVIL} px: todas las tarjetas miden lo que el contenedor', anchos['tarjetas'] and all(a == anchos['rejilla'] for a in anchos['tarjetas']), str(anchos))
    await nav.enviar('Emulation.clearDeviceMetricsOverride')


async def probar_escape_cajon_escritorio(nav):
    """En escritorio, Escape cierra el cajón solo si el foco está dentro de él."""
    await nav.enviar('Emulation.setDeviceMetricsOverride', width=1280, height=800, deviceScaleFactor=1, mobile=False)
    await nav.evaluar('location.hash = "#hoy"')
    await nav.esperar(500)
    for foco, esperado, nombre in (('#cajon-titulo', True, 'con el foco dentro, lo cierra'), ('h1', False, 'con el foco fuera, no lo cierra')):
        await nav.evaluar('mostrarCajon(true); 0')
        await nav.esperar(300)
        await nav.evaluar(f'(() => {{ const e = document.querySelector("{foco}"); e.tabIndex = -1; e.focus(); }})(); 0')
        await nav.enviar('Input.dispatchKeyEvent', type='keyDown', key='Escape', code='Escape', windowsVirtualKeyCode=27)
        await nav.enviar('Input.dispatchKeyEvent', type='keyUp', key='Escape', code='Escape', windowsVirtualKeyCode=27)
        await nav.esperar(300)
        comprobar(f'Escape en escritorio: {nombre}', await nav.evaluar('document.querySelector("#cajon").hidden') == esperado)
    await nav.evaluar('mostrarCajon(false); 0')
    await nav.enviar('Emulation.clearDeviceMetricsOverride')


async def probar_abierto_desde_disco(nav):
    await nav.abrir('file://' + os.path.join(RAIZ_PROYECTO, 'index.html'))
    comprobar('Abierto con doble clic (file://) carga sin errores', await nav.texto('h1') != '')


def probar_estructura_publicacion():
    """El index.html conserva la estructura con la que se publica en claude.ai, y construir.py avisa si cambia."""
    construir = cargar_construir()
    # Sin la función (código anterior) las dos comprobaciones fallan: no hay nada que avise
    comprobar_estructura = getattr(construir, 'comprobar_estructura_publicacion', lambda texto: None)
    with open(os.path.join(RAIZ_PROYECTO, 'index.html'), encoding='utf-8') as fichero:
        html = fichero.read()
    comprobar('Publicación: el index.html tiene un único <title>, «</head>\\n<body>\\n» una vez y acaba en «</body>\\n</html>\\n»',
              comprobar_estructura(html) == [], str(comprobar_estructura(html)))
    # Cada estropicio tiene que salir como problema: si no, el aviso no serviría
    estropeados = {
        'dos <title>': html.replace('</title>', '</title>\n<title>Otro</title>', 1),
        '«</head>» y «<body>» en la misma línea': html.replace('</head>\n<body>\n', '</head><body>\n', 1),
        'cierre final distinto': html[:-len('</body>\n</html>\n')] + '</body></html>',
        '«</body>» dentro del JavaScript': html.replace('<script>\n', '<script>\n// </body>\n', 1),
    }
    no_detectados = [nombre for nombre, texto in estropeados.items() if not comprobar_estructura(texto)]
    if comprobar_estructura(html) is None:
        no_detectados = list(estropeados)
    comprobar('Publicación: construir.py detecta cada cambio de estructura (dos <title>, cabeza y cuerpo juntos, otro cierre, «</body>» de más)',
              not no_detectados, str(no_detectados))


def cargar_construir():
    """Devuelve el módulo construir.py (para probar sus comprobaciones sin ejecutarlo)."""
    import importlib.util
    especificacion = importlib.util.spec_from_file_location('construir', os.path.join(RAIZ_PROYECTO, 'construir.py'))
    construir = importlib.util.module_from_spec(especificacion)
    especificacion.loader.exec_module(construir)
    return construir


def probar_cruces_entre_secciones():
    """construir.py encuentra los cruces entre secciones (Etapa 7b): núcleo → sección y sección → otra sección."""
    construir = cargar_construir()
    buscar_cruces = getattr(construir, 'buscar_cruces', None)
    if buscar_cruces is None:
        comprobar('Cruces: construir.py encuentra los usos entre secciones de unos ficheros inventados', False, 'no existe buscar_cruces')
        comprobar('Cruces: en el src/ de verdad, si el núcleo usa algo de una sección, sale ese cruce (y solo ese)', False, 'no existe buscar_cruces')
        return
    inventados = {
        'nucleo/js/01-base.js': 'const AJUSTE_BASE = 1;\nfunction ayudaComun() { return usarHogar(); }\n',
        'secciones/hogar/js/01-hogar.js': 'function usarHogar() { return ayudaComun() + AJUSTE_BASE; }\nfunction platoDeHogar() {}\n',
        'secciones/estudios/js/01-estudios.js': ('// usarHogar solo sale aquí, en un comentario, y como propiedad (datos.usarHogar)\n'
                                                 'function deEstudios(datos) { return datos.usarHogar + [...lista].length + otraDeEstudios(); }\n'
                                                 'const lista = [platoDeHogar];\n'),
        'secciones/estudios/js/02-mas.js': ('function otraDeEstudios() { return deEstudios({}); }\n'
                                            'function contar() { const platoDeHogar = 1; return platoDeHogar; }\n'),
        'js/20-proyectos.js': 'function deProyectos() { return "https://ejemplo.org//" + deEstudios(); }\n',
    }
    cruces, repetidos = buscar_cruces(inventados)
    encontrados = sorted((ruta, nombre) for ruta, _, nombre, _, _ in cruces)
    esperados = [('js/20-proyectos.js', 'deEstudios'), ('nucleo/js/01-base.js', 'usarHogar'),
                 ('secciones/estudios/js/01-estudios.js', 'platoDeHogar')]
    comprobar('Cruces: construir.py encuentra los usos entre secciones de unos ficheros inventados (y no cuenta propiedades, '
              'comentarios, variables locales con el mismo nombre ni lo que una sección usa del núcleo o de sí misma)', encontrados == esperados and not repetidos,
              f'{encontrados} {repetidos}')
    # En el src/ de verdad: se elige un nombre de una sección y se añade su uso a un fichero del núcleo (en memoria).
    # Tiene que salir ese cruce nuevo, y solo ese: así la prueba vale mientras los ficheros cambian de carpeta.
    reales = construir.leer_ficheros_javascript()
    antes, _ = buscar_cruces(reales)
    de_seccion = next((nombre, ruta) for ruta, codigo in reales.items() if construir.seccion_de(ruta) != construir.NUCLEO
                      for nombre in construir.PATRON_DEFINICION.findall(construir.quitar_comentarios(codigo))
                      if not nombre.startswith('estado'))
    del_nucleo = next(ruta for ruta in reales if construir.seccion_de(ruta) == construir.NUCLEO and de_seccion[0] not in reales[ruta])
    con_cruce = dict(reales, **{del_nucleo: reales[del_nucleo] + f'\nvoid {de_seccion[0]};\n'})
    despues, _ = buscar_cruces(con_cruce)
    nuevos = sorted(set((ruta, nombre, definicion) for ruta, _, nombre, definicion, _ in despues)
                    - set((ruta, nombre, definicion) for ruta, _, nombre, definicion, _ in antes))
    comprobar('Cruces: en el src/ de verdad, si el núcleo usa algo de una sección, sale ese cruce (y solo ese)',
              nuevos == [(del_nucleo, de_seccion[0], de_seccion[1])], f'{de_seccion} en {del_nucleo}: {nuevos}')


def probar_cruces_css():
    """construir.py encuentra los cruces de CSS (Etapa 7b, paso 12): una sección que da formato a piezas del núcleo
    o de otra sección, y el núcleo dando formato a piezas de una sola sección."""
    construir = cargar_construir()
    buscar_cruces_css = getattr(construir, 'buscar_cruces_css', None)
    if buscar_cruces_css is None:
        comprobar('Cruces de CSS: construir.py los encuentra en unos ficheros inventados', False, 'no existe buscar_cruces_css')
        comprobar('Cruces de CSS: en el src/ de verdad no queda ninguno', False, 'no existe buscar_cruces_css')
        return
    js = {
        'js/13-paginas.js': 'const html = `<svg class="grafica"><rect class="grafica-barra"></rect></svg><div class="tarjeta">`;',
        'secciones/hogar/js/15-hogar.js': ('const fila = `<li class="fila-movimiento"><span class="importe">1</span></li>`;\n'
                                           'const estado = `<div class="disponible estado-${valor}">`;  // montada por partes'),
        'secciones/estudios/js/27-estudios.js': ('const nota = `<span class="importe">7</span><div class="tarjeta">`;\n'
                                                 'elemento.classList.add("solo-estudios");\n'
                                                 '// class="solo-en-un-comentario" no cuenta'),
    }
    css = {
        'secciones/hogar/estilos/05-hogar.css': ('/* .grafica-barra en un comentario no cuenta */\n'
                                                 '.fila-movimiento .importe { margin-left: auto; }\n'  # Limitada a una pieza suya
                                                 '.importe { font-weight: 600; }\n'                    # Estudios también la pinta
                                                 '.disponible.estado-cerca { color: orange; }\n'       # estado-cerca: por partes
                                                 '@media (max-width: 760px) {\n  .grafica-barra { fill: red; }\n}\n'),
        'estilos/04-comun.css': ('.tarjeta .importe { padding: 0; }\n'     # Pieza de dos secciones: es del núcleo
                                 '.tarjeta .solo-estudios, .tarjeta { margin: 0; }\n'
                                 '.solo-en-un-comentario { color: red; }\n'),
    }
    encontrados = [(ruta, linea, selector, otras) for ruta, _, linea, selector, otras in buscar_cruces_css(css, js, '')]
    esperados = [('secciones/hogar/estilos/05-hogar.css', 3, '.importe', ['estudios']),
                 ('secciones/hogar/estilos/05-hogar.css', 6, '.grafica-barra', ['núcleo']),
                 ('estilos/04-comun.css', 2, '.tarjeta .solo-estudios', ['estudios'])]
    comprobar('Cruces de CSS: construir.py los encuentra en unos ficheros inventados (una sección que da formato a piezas '
              'de otra o del núcleo, también dentro de @media, y el núcleo a una pieza de una sola sección), con su línea; '
              'no cuenta comentarios, reglas limitadas a una pieza propia, piezas compartidas ni las montadas por partes',
              sorted(encontrados) == sorted(esperados), str(encontrados))
    reales = construir.todos_los_cruces_css()
    comprobar('Cruces de CSS: en el src/ de verdad no queda ninguno', reales == [], str(reales))
    comprobar('Cruces: construir.py para (no solo avisa) si hay alguno, de JavaScript o de CSS (desde el final de la Etapa 7b)',
              getattr(construir, 'MODO_CRUCES', None) == getattr(construir, 'MODO_PARAR', 'sin modo «parar»'),
              str(getattr(construir, 'MODO_CRUCES', None)))


def probar_construir_lee_carpetas():
    """construir.py une también src/nucleo/ y src/secciones/<sección>/, por orden de nombre y no de carpeta (Etapa 7b)."""
    construir = cargar_construir()
    ficheros = {
        'pagina.html': '<!doctype html>\n<html>\n<head>\n<title>P</title>\n<style>\n/* INCLUIR: estilos */\n</style>\n</head>\n<body>\n'
                       '<script type="application/json">\n/* INCLUIR: ejemplo */\n</script>\n<script>\n/* INCLUIR: javascript */\n</script>\n</body>\n</html>\n',
        'js/01-configuracion.js': 'const A = 1;', 'js/99-arranque.js': 'arrancar();',
        'nucleo/js/02-fechas.js': 'function hoy() {}',
        'secciones/hogar/js/00-seccion.js': 'registrarSeccion("hogar");', 'secciones/hogar/js/03-hogar.js': 'function plato() {}',
        'secciones/estudios/js/00-seccion.js': 'registrarSeccion("estudios");',
        'estilos/01-base.css': 'body {}', 'secciones/estudios/estilos/21-estudios.css': '.nota {}', 'nucleo/estilos/99-movil.css': '@media {}',
        'secciones/estudios/LEEME.md': 'No se une: no está en js/ ni en estilos/.',
    }
    with tempfile.TemporaryDirectory() as carpeta:
        fuentes = os.path.join(carpeta, 'src')
        for ruta, texto in ficheros.items():
            os.makedirs(os.path.dirname(os.path.join(fuentes, ruta)), exist_ok=True)
            with open(os.path.join(fuentes, ruta), 'w', encoding='utf-8') as fichero:
                fichero.write(texto + '\n')
        try:
            html = construir.construir_html(fuentes)
            secciones = {ruta: construir.seccion_de(ruta) for ruta in construir.leer_ficheros_javascript(fuentes)}
        except TypeError as error:  # Código anterior: construir_html() no recibe carpeta
            html, secciones = '', str(error)
    origenes = re.findall(r'/\* ===== (\S+) ===== \*/', html)
    esperados = ['src/estilos/01-base.css', 'src/secciones/estudios/estilos/21-estudios.css', 'src/nucleo/estilos/99-movil.css',
                 'src/secciones/estudios/js/00-seccion.js', 'src/secciones/hogar/js/00-seccion.js', 'src/js/01-configuracion.js',
                 'src/nucleo/js/02-fechas.js', 'src/secciones/hogar/js/03-hogar.js', 'src/js/99-arranque.js']
    comprobar('Construir: une src/, src/nucleo/ y src/secciones/<sección>/ por el nombre del fichero (no por la carpeta)',
              origenes == esperados and 'LEEME' not in html, str(origenes))
    comprobar('Construir: la sección de cada fichero sale de su carpeta (secciones/<sección>/ o núcleo)',
              secciones == {'js/01-configuracion.js': 'núcleo', 'nucleo/js/02-fechas.js': 'núcleo',
                            'secciones/estudios/js/00-seccion.js': 'estudios', 'secciones/hogar/js/00-seccion.js': 'hogar',
                            'secciones/hogar/js/03-hogar.js': 'hogar', 'js/99-arranque.js': 'núcleo'}, str(secciones))


async def probar_avisos_de_subpestanas_nucleo(nav):
    """Contadores «⚠ N» de las subpestañas: el núcleo los pinta con lo que declara cada parte (avisos), no pinta nada con 0
    y el lector oye «N pendientes de atención» (singular con 1) sin leer el icono."""
    pestanas = await nav.evaluar('''(() => {
        const caja = document.createElement("div");
        caja.innerHTML = htmlSubpestanas("hoy", "ahora", { ahora: 2, proximas: 1, semana: 0 });
        return [...caja.querySelectorAll("[role=tab]")].map((boton) => ({
          visible: boton.querySelector("[aria-hidden=true]")?.textContent ?? null,
          lector: boton.querySelector(".solo-lector")?.textContent ?? null,
          icono: !!boton.querySelector("svg[aria-hidden=true]") }));
      })()''')
    comprobar('Avisos de subpestañas: plural y singular para el lector',
              pestanas[0]['lector'] == '2 pendientes de atención' and pestanas[1]['lector'] == '1 pendiente de atención', str(pestanas))
    comprobar('Avisos de subpestañas: con icono y número visibles; sin avisos, nada',
              pestanas[0]['icono'] and pestanas[0]['visible'] == '2' and pestanas[2]['lector'] is None and pestanas[2]['visible'] is None, str(pestanas))
    cuentas = await nav.evaluar('contarAvisosDeSubpestanas("ajustes", {}, "2026-11-04")')
    comprobar('Avisos de subpestañas: una página sin `avisos` (Ajustes) cuenta 0 en todas', len(cuentas) > 0 and all(n == 0 for n in cuentas.values()), str(cuentas))


async def probar_subpestana_activa_entera_movil(nav):
    """Barra de subpestañas a 390 px: al activar la última (Balance en Hogar, Fuentes en Estudios) la barra se desplaza lo
    justo y la pestaña activa queda entera dentro de ella."""
    await nav.enviar('Emulation.setDeviceMetricsOverride', width=ANCHO_MOVIL, height=ALTO_MOVIL, deviceScaleFactor=2, mobile=True)
    for pagina, ultima in (('hogar', 'balance'), ('estudios', 'fuentes')):
        await nav.evaluar(f'location.hash = "#{pagina}"; 0')
        await nav.esperar(600)
        await nav.evaluar(f'location.hash = "#{pagina}/{ultima}"; 0')
        await nav.esperar(700)
        caja = await nav.evaluar('''(() => { const barra = document.querySelector("#contenido .subpestanas");
            const activa = barra.querySelector("[role=tab][aria-selected=true]");
            const b = barra.getBoundingClientRect(), a = activa.getBoundingClientRect();
            return { id: activa.dataset.subpestana, izquierda: a.left - b.left, derecha: b.right - a.right }; })()''')
        comprobar(f'Subpestañas a {ANCHO_MOVIL} px: en {pagina}, la activa ({ultima}) queda entera dentro de la barra',
                  caja['id'] == ultima and caja['izquierda'] >= -1 and caja['derecha'] >= -1, str(caja))
    await nav.enviar('Emulation.clearDeviceMetricsOverride')
