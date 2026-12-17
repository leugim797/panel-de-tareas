"""Ayudas comunes de las pruebas del navegador (Etapa 7b).

Lo que usan las pruebas del núcleo y de varias secciones: comprobar(), el Navegador (Chrome por su protocolo de
depuración), las constantes y las funciones de apoyo compartidas. Las pruebas de una sola sección van en
src/secciones/<sección>/pruebas/; las del núcleo, en pruebas/prueba_nucleo.py. Se lanzan todas con
pruebas/prueba_navegador.py.
"""
import asyncio
import datetime
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

import websockets

RAIZ_PROYECTO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUERTO_SERVIDOR = 8765
PUERTO_DEPURACION = 9333
URL_PANEL = f'http://127.0.0.1:{PUERTO_SERVIDOR}/index.html'
ANCHO_ESCRITORIO, ALTO_ESCRITORIO = 1360, 1000
ANCHO_MOVIL, ALTO_MOVIL = 390, 844
ANCHO_BARRA_LATERAL_PX = 208   # Barra de navegación de la izquierda en PC (--ancho-barra-lateral)
ANCHO_MOVIL_ESTRECHO = 360  # Móviles Android pequeños
TOQUE_MINIMO_PX = 44
NOMBRES_CHROME = ['google-chrome', 'chromium', 'chromium-browser']
SECCIONES_SEPARADAS = ['hogar', 'proyectos', 'estudios', 'hoy']  # Etapa 7b: secciones ya en src/secciones/<sección>/ (se añade cada una al moverla)

resultados = []


def comprobar(nombre, correcto, detalle=''):
    """Apunta el resultado de una comprobación y lo escribe en pantalla."""
    resultados.append((nombre, bool(correcto)))
    marca = 'OK   ' if correcto else 'FALLO'
    print(f'{marca} {nombre}' + (f'  [{detalle}]' if detalle else ''))


def buscar_chrome():
    """Devuelve la ruta del ejecutable de Chrome o Chromium, o termina si no hay ninguno."""
    for nombre in NOMBRES_CHROME:
        ruta = shutil.which(nombre)
        if ruta:
            return ruta
    sys.exit('No se encontró Chrome ni Chromium.')


class Navegador:
    """Envoltorio pequeño sobre el protocolo de depuración de Chrome."""

    def __init__(self, conexion):
        self.conexion = conexion
        self.ultimo_id = 0
        self.errores_js = []
        self.errores_consola = []  # console.error y errores del navegador (los mira la prueba de la 6b)
        self.consola = []          # Todo lo que se escribe en la consola (la prueba de las prácticas busca nombres ajenos)

    async def enviar(self, metodo, **parametros):
        """Envía una orden a Chrome y espera su respuesta (apuntando los errores de JavaScript que lleguen)."""
        self.ultimo_id += 1
        mi_id = self.ultimo_id
        await self.conexion.send(json.dumps({'id': mi_id, 'method': metodo, 'params': parametros}))
        while True:
            mensaje = json.loads(await self.conexion.recv())
            if mensaje.get('method') == 'Runtime.exceptionThrown':
                self.errores_js.append(mensaje['params']['exceptionDetails'].get('exception', {}).get('description'))
            if mensaje.get('method') == 'Runtime.consoleAPICalled':
                texto = ' '.join(str(a.get('value', a.get('description', ''))) for a in mensaje['params']['args'])
                self.consola.append(texto)
                if mensaje['params']['type'] == 'error':
                    self.errores_consola.append(texto)
            if mensaje.get('method') == 'Log.entryAdded' and mensaje['params']['entry']['level'] == 'error':
                self.errores_consola.append(mensaje['params']['entry']['text'])
            if mensaje.get('id') == mi_id:
                return mensaje.get('result', mensaje.get('error'))

    async def evaluar(self, expresion):
        """Ejecuta JavaScript en la página (esperando si devuelve una promesa) y devuelve el resultado."""
        respuesta = await self.enviar('Runtime.evaluate', expression=expresion, awaitPromise=True, returnByValue=True)
        if 'exceptionDetails' in respuesta:
            raise RuntimeError(respuesta['exceptionDetails'])
        return respuesta['result'].get('value')

    async def esperar(self, milisegundos=300):
        await asyncio.sleep(milisegundos / 1000)

    async def abrir(self, url, espera=1500):
        await self.enviar('Page.navigate', url=url)
        await self.esperar(espera)

    async def captura(self, ruta):
        respuesta = await self.enviar('Page.captureScreenshot', captureBeyondViewport=True)
        with open(ruta, 'wb') as fichero:
            fichero.write(base64.b64decode(respuesta['data']))

    async def pulsar(self, selector, espera=300):
        await self.evaluar(f'document.querySelector({json.dumps(selector)}).click()')
        await self.esperar(espera)

    async def texto(self, selector):
        return await self.evaluar(f'document.querySelector({json.dumps(selector)})?.textContent')

    async def pulsar_opcion_dialogo(self, indice, espera=800):
        """Pulsa un botón del diálogo: -1 = Cancelar, 0 = primera opción, 1 = segunda…"""
        await self.pulsar(f'#dialogo-botones [data-indice="{indice}"]', espera)

    async def se_ve(self, selector):
        """Devuelve true si el elemento se ve de verdad (no basta con mirar el atributo hidden)."""
        return await self.evaluar(f'(e => !!e && e.getClientRects().length > 0)(document.querySelector({json.dumps(selector)}))')

    async def contar_tareas(self):
        return await self.evaluar('store.list("tasks").then(l => l.length)')


# ---------------------------------------------------------------------------
# Etapa 2b: bloques de Hoy
# ---------------------------------------------------------------------------

def tarea(id, fecha=None, hecha=False, **otros):
    """Crea una tarea mínima para las pruebas de lógica."""
    datos = {'id': id, 'titulo': id, 'hecha': hecha, 'categoria': 'otra'}
    if fecha:
        datos['fecha'] = fecha
    datos.update(otros)
    return datos


# ---------------------------------------------------------------------------
# Etapa 3a: Hogar (tareas, menú, platos y compra)
# ---------------------------------------------------------------------------

def js_elegir_en_desplegable(selector, valor):
    """Devuelve el JavaScript que elige un valor en un desplegable y avisa del cambio, como haría una persona."""
    return f'(s => {{ s.value = {json.dumps(valor)}; s.dispatchEvent(new Event("change", {{ bubbles: true }})); }})(document.querySelector({json.dumps(selector)}))'


async def dialogo_abierto(nav):
    return await nav.evaluar('document.querySelector("#dialogo").open')


# ---------------------------------------------------------------------------
# Etapa 5b: lectores, sincronización y fuentes en Estudios
# ---------------------------------------------------------------------------

def leer_fichero_ejemplo(nombre):
    with open(os.path.join(RAIZ_PROYECTO, 'datos-ejemplo', nombre), encoding='utf-8') as fichero:
        return fichero.read()


def a_dma(fecha):
    """«2026-11-06» → «06/11/2026» (como lo escribe la hoja Agenda)."""
    return f'{fecha[8:10]}/{fecha[5:7]}/{fecha[0:4]}'


# agenda-ejemplo.txt se copió el 2 nov 2026 (su columna «Días que faltan» cuenta desde ese día) y sus fechas son fijas.
# Como una fila con fecha pasada se marca hecha sola, las lecturas de la Agenda se prueban como si hoy fuera ese día:
# así dan lo mismo con el día real que con «--fecha». (Recargar la página quita la simulación.)
DIA_AGENDA_EJEMPLO = '2026-11-02'


# Devuelve el código que pone la última lectura de cada fuente hace tantos días (None = nunca).
def js_ultimas_lecturas(dias_excel, dias_canvas):
    momento = lambda dias: 'null' if dias is None else f'new Date(sumarDias(obtenerHoy(), -{dias}) + "T12:00:00").toISOString()'
    return f'guardarAjuste({{ ultimaLecturaExcel: {momento(dias_excel)}, ultimaSyncCanvas: {momento(dias_canvas)} }})'


async def texto_linea_estado(nav):
    return ' '.join((await nav.evaluar('document.querySelector(".linea-estado-fuentes").innerText')).split())


# ---------------------------------------------------------------------------
# Filas de la Agenda con fecha pasada: se marcan hechas solas
# ---------------------------------------------------------------------------

def fila_agenda(asignatura, titulo, fecha):
    """Devuelve una línea de la hoja Agenda (asignatura, asunto y fecha dd/mm/aaaa) con fecha «AAAA-MM-DD»."""
    return f'{asignatura}\t{titulo}\t{a_dma(fecha)}'


async def tarea_por_titulo(nav, titulo):
    return await nav.evaluar(f'store.list("tasks").then(l => l.find(t => t.titulo === {json.dumps(titulo)}) || null)')


# ---------------------------------------------------------------------------
# Arreglos del 3 nov: asignaturas, etiqueta de la fuente, cambio de página, borrar y descartar
# ---------------------------------------------------------------------------

COLECCIONES_ARREGLOS = ['tasks', 'asignaturas', 'notas', 'cambiosFuentes', 'foco', 'proyectos', 'paraHoy']


async def guardar_colecciones(nav):
    """Devuelve una copia de las colecciones que tocan estas pruebas, para dejarlas como estaban al acabar."""
    return await nav.evaluar(f'Promise.all({json.dumps(COLECCIONES_ARREGLOS)}.map(c => store.list(c)))')


async def restaurar_colecciones(nav, copia):
    """Deja las colecciones exactamente como en la copia (quita lo nuevo y vuelve a poner lo de antes)."""
    await nav.evaluar(f'''(async (nombres, copia) => {{
        for (const [i, nombre] of nombres.entries()) {{
            for (const doc of await store.list(nombre)) await store.remove(nombre, doc.id);
            for (const doc of copia[i]) await store.set(nombre, doc.id, doc);
        }}
    }})({json.dumps(COLECCIONES_ARREGLOS)}, {json.dumps(copia)})''')
    await nav.esperar(500)


async def elegir_para_hoy(nav, elemento_id, espera=700):
    """Copia a «Para hoy» (lo que hace el botón «Para hoy» de «Próximas tareas») la tarea o el paso con ese id
    (los pasos, «paso:<id>») y espera al repintado."""
    await nav.evaluar(f'leerTareasYPasos().then(l => copiarAParaHoy(l.find(e => e.id === {json.dumps(elemento_id)})))')
    await nav.esperar(espera)


async def leer_agenda(nav, texto):
    """Sincroniza el Excel con el texto de la Agenda (sin pasar por la pantalla) y devuelve el resumen."""
    return await nav.evaluar(f'fuentes.leerExcel({{ texto: {json.dumps(texto)} }}).then(r => sincronizarFuente("excel", r.filas))')


async def contar_por_titulo(nav, titulo):
    return await nav.evaluar(f'store.list("tasks").then(l => l.filter(t => t.titulo === {json.dumps(titulo)}).length)')


async def pulsar_si_hay(nav, selector, espera=700):
    """Pulsa el elemento si existe (con el código anterior puede no existir) y devuelve si estaba."""
    hay = await nav.evaluar(f'(e => {{ if (e) e.click(); return !!e; }})(document.querySelector({json.dumps(selector)}))')
    await nav.esperar(espera)
    return hay
JS_HECHAS_SEMANA = '[...document.querySelectorAll("[aria-labelledby=titulo-grafica] td")].map(td => parseInt(td.textContent)).filter(n => !isNaN(n)).reduce((a, b) => a + b, 0)'


async def texto_de(nav, selector):
    return await nav.evaluar(f'document.querySelector({json.dumps(selector)})?.textContent || ""')


# ---------------------------------------------------------------------------
# Prácticas: sincronización y estados (DISENO_FUENTES_FECHAS_Y_PRACTICAS.md, sección 3)
# Las prácticas leídas se pasan directamente a sincronizarPracticas (sin conector). Lo que devuelve el lector no
# lleva nombres de personas, así que estos datos tampoco.
# ---------------------------------------------------------------------------

def dia_mas(dia, dias):
    """Recibe un día AAAA-MM-DD y un número de días; devuelve el día que resulta."""
    return (datetime.date.fromisoformat(dia) + datetime.timedelta(days=dias)).isoformat()


# Base de datos de claude.ai simulada y compartida por dos pestañas del mismo contexto (dos «dispositivos»). El
# estado vive en IndexedDB y cada escritura se aplica entera en una transacción, como en un servidor (no en
# localStorage: lo que escribe una pestaña llega a la otra con retraso, y dos escrituras podían leer el mismo estado
# viejo). Cada escritura tarda window.__latenciaMs en llegar y otro tanto en confirmarse, y los cambios llegan a cada
# pestaña window.__retrasoEventosMs después, en el orden en que se hicieron (número de orden «n»).
JS_BASE_DOS_DISPOSITIVOS = r'''
(() => {
  const canal = new BroadcastChannel('base2');
  const oyentes = [];
  window.__llamadas = [];
  window.__latenciaMs = 25;
  window.__retrasoEventosMs = 60;
  const esperar = (ms) => new Promise((r) => setTimeout(r, ms));
  const copia = (d) => JSON.parse(JSON.stringify(d));
  const esObjeto = (v) => v && typeof v === 'object' && !Array.isArray(v);
  const mezclar = (a, b) => { const r = { ...a }; for (const [k, v] of Object.entries(b)) r[k] = esObjeto(v) && esObjeto(r[k]) ? mezclar(r[k], v) : v; return r; };
  const foto = (id, datos) => ({ id, exists: datos !== undefined, data: () => (datos === undefined ? undefined : copia(datos)),
    metadata: { fromCache: false, hasPendingWrites: false } });
  // Una sola fila { estado, orden } en IndexedDB; cada transacción la lee y la escribe sin que otra se cuele
  const abierta = new Promise((resolver, rechazar) => {
    const peticion = indexedDB.open('base2', 1);
    peticion.onupgradeneeded = () => peticion.result.createObjectStore('base');
    peticion.onsuccess = () => resolver(peticion.result);
    peticion.onerror = () => rechazar(peticion.error);
  });
  async function transaccion(modo, trabajo) {
    const bd = await abierta;
    return new Promise((resolver, rechazar) => {
      const t = bd.transaction('base', modo);
      const almacen = t.objectStore('base');
      let resultado;
      const lectura = almacen.get('todo');
      lectura.onsuccess = () => {
        const fila = lectura.result || { estado: {}, orden: 0 };
        resultado = trabajo(fila);
        if (modo === 'readwrite' && resultado !== false) almacen.put(fila, 'todo');
      };
      t.oncomplete = () => resolver(resultado);
      t.onerror = () => rechazar(t.error);
    });
  }
  window.__leerBase = () => transaccion('readonly', (fila) => fila.estado);
  // Los cambios se entregan en orden: si llega antes uno posterior, espera a los que faltan
  let siguiente = null;
  const enEspera = new Map();
  function recibir(cambio) {
    if (siguiente === null) return;   // Aún no se ha leído el estado inicial: ese cambio ya va dentro
    if (cambio.n < siguiente) return;
    enEspera.set(cambio.n, cambio);
    while (enEspera.has(siguiente)) {
      const { col, id, tipo, datos } = enEspera.get(siguiente);
      enEspera.delete(siguiente++);
      const docCambio = { type: tipo, doc: foto(id, datos) };
      oyentes.filter((o) => o.col === col).forEach((o) => o.next({ docs: [], size: 0, empty: true,
        metadata: { fromCache: false, hasPendingWrites: false }, docChanges: () => [docCambio] }));
    }
  }
  canal.onmessage = (e) => setTimeout(() => recibir(e.data), window.__retrasoEventosMs);
  const inicial = transaccion('readonly', (fila) => { siguiente = fila.orden + 1; return fila.estado; });
  async function escribir(tipo, col, id, cambiar) {
    window.__llamadas.push({ tipo, col, id });
    await esperar(window.__latenciaMs);
    const clave = col + '/' + id;
    const cambio = await transaccion('readwrite', (fila) => {
      const anterior = fila.estado[clave];
      if (cambiar(fila.estado, clave) === false) return false;   // update de un documento que no existe: no cambia nada
      fila.orden += 1;
      return { n: fila.orden, col, id, tipo: tipo === 'delete' ? 'removed' : (anterior !== undefined ? 'modified' : 'added'),
               datos: tipo === 'delete' ? (anterior ?? {}) : fila.estado[clave] };
    });
    if (cambio) {
      canal.postMessage(cambio);
      setTimeout(() => recibir(cambio), window.__retrasoEventosMs);
    }
    await esperar(window.__latenciaMs);
    return cambio;
  }
  const db = {
    collection(col) {
      return {
        onSnapshot(next) {
          oyentes.push({ col, next });
          inicial.then((estado) => {
            const docs = Object.entries(estado).filter(([p]) => p.startsWith(col + '/')).map(([p, d]) => foto(p.split('/')[1], d));
            next({ docs, size: docs.length, empty: !docs.length, metadata: { fromCache: false, hasPendingWrites: false },
              docChanges: () => docs.map((doc) => ({ type: 'added', doc })) });
          });
          return () => {};
        },
        doc(id) {
          const clave = col + '/' + id;
          return {
            async get() { await esperar(window.__latenciaMs); return foto(id, (await window.__leerBase())[clave]); },
            set: (datos) => escribir('set', col, id, (estado) => { estado[clave] = copia(datos); }),
            async update(datos) {
              const hecho = await escribir('update', col, id, (estado) => {
                if (!(clave in estado)) return false;
                estado[clave] = mezclar(estado[clave], copia(datos));
              });
              if (!hecho) { const e = new Error('no existe'); e.code = 'invalid_argument'; throw e; }
            },
            delete: () => escribir('delete', col, id, (estado) => { delete estado[clave]; })
          };
        }
      };
    }
  };
  window.claude = { use: async (nombre) => (nombre === 'db' ? db : null) };
})();
'''


async def abrir_otra_pestana(navegador_cdp, contexto, url, guiones):
    """Abre otra pestaña en un contexto ya creado (comparte su localStorage): el segundo «dispositivo». Va en su propia
    ventana para que las dos estén visibles: Chrome frena los temporizadores de una pestaña oculta."""
    objetivo = (await navegador_cdp.enviar('Target.createTarget', url='about:blank', browserContextId=contexto,
                                           newWindow=True))['targetId']
    objetivos = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json'))
    direccion = next(o['webSocketDebuggerUrl'] for o in objetivos if o['id'] == objetivo)
    conexion = await websockets.connect(direccion, max_size=50_000_000)
    pestana = Navegador(conexion)
    for dominio in ('Runtime.enable', 'Page.enable', 'Log.enable'):
        await pestana.enviar(dominio)
    for guion in guiones:
        await pestana.enviar('Page.addScriptToEvaluateOnNewDocument', source=guion)
    await pestana.enviar('Page.navigate', url=url)
    return pestana, conexion


async def apartar_gastos_de_la_semana(nav, dia):
    """Quita los gastos variables de la semana de ese día (de lunes a domingo) y los devuelve, para poner otra vez con
    devolver_gastos. Desde I-16 un gasto variable de la semana quita el aviso «Toca hoy» de Hogar, y otras pruebas
    dejan alguno: las que miran el aviso los apartan un momento."""
    return await nav.evaluar(f'''(async (semana) => {{
        const deLaSemana = (await store.list("gastos")).filter((g) => g.tipo === "variable" && semana.includes(g.fecha));
        for (const g of deLaSemana) await store.remove("gastos", g.id);
        return deLaSemana; }})(calcularSemana("{dia}"))''')


async def devolver_gastos(nav, gastos):
    """Vuelve a guardar tal cual los gastos que devolvió apartar_gastos_de_la_semana."""
    await nav.evaluar(f'Promise.all({json.dumps(gastos or [], ensure_ascii=False)}.map((g) => store.set("gastos", g.id, g)))')


async def evaluar_o_nada(nav, expresion):
    """Evalúa la expresión; si da un error (por ejemplo, una función que aún no existe) devuelve None: así la
    comprobación sale como FALLO en vez de parar la batería."""
    try:
        return await nav.evaluar(expresion)
    except RuntimeError:
        return None


def js_tarjeta(clave):
    return f'document.querySelector(\'section[data-plegable="{clave}"]\')'


async def estado_tarjeta(nav, clave):
    """Devuelve cómo está una tarjeta plegable: si existe, aria-expanded de su flecha, si su cuerpo se ve, el texto
    visible de su cabecera y si la flecha es un button que controla el cuerpo (None en cada cosa que no esté)."""
    return await evaluar_o_nada(nav, f'''(t => {{
        if (!t) return {{ existe: false }};
        const boton = t.querySelector('.boton-plegar');
        const cuerpo = boton && document.getElementById(boton.getAttribute('aria-controls'));
        const cabecera = t.querySelector('.tarjeta-cabecera');
        return {{ existe: true, expandida: boton ? boton.getAttribute('aria-expanded') : null,
                 esBoton: !!boton && boton.tagName === 'BUTTON' && boton.type === 'button',
                 cuerpoSeVe: cuerpo ? cuerpo.getClientRects().length > 0 : null, cuerpoEnLaTarjeta: !!cuerpo && t.contains(cuerpo),
                 cabecera: cabecera ? cabecera.innerText.replace(/\\s+/g, ' ').trim() : '',
                 visible: t.innerText.replace(/\\s+/g, ' ').trim() }};
    }})({js_tarjeta(clave)})''') or {'existe': False}


# ---------------------------------------------------------------------------
# Etapa 6b: leer el Excel con el conector de Microsoft 365 (simulado)
# Es prueba_6b.js (Playwright) pasada a esta batería, con los mismos 7 escenarios y las mismas
# 27 comprobaciones. La base de datos simulada (base_simulada.js) y el conector simulado (dentro de
# prueba_6b.js) se leen de esos ficheros al empezar: si cambian allí, esta prueba usa lo nuevo.
# ---------------------------------------------------------------------------

FICHERO_BASE_SIMULADA = os.path.join(RAIZ_PROYECTO, 'pruebas', 'base_simulada.js')
FICHERO_PRUEBA_6B = os.path.join(RAIZ_PROYECTO, 'pruebas', 'prueba_6b.js')


async def leer_base_simulada(nav):
    """Devuelve la base simulada de base_simulada.js como texto de JavaScript (Chrome evalúa su «module.exports»)."""
    with open(FICHERO_BASE_SIMULADA, encoding='utf-8') as fichero:
        return await nav.evaluar(f'(() => {{ const module = {{}}; {fichero.read()}; return module.exports; }})()')


async def leer_simulados_6b(nav):
    """Devuelve (base simulada, conector simulado) como texto de JavaScript, sacado de los .js de la 6b.
    Chrome evalúa el «module.exports» y la plantilla `…`, así los escapes se leen igual que en Node."""
    base = await leer_base_simulada(nav)
    with open(FICHERO_PRUEBA_6B, encoding='utf-8') as fichero:
        encontrado = re.search(r'const conectorSimulado = `(.*?)`;', fichero.read(), re.S)
    if not encontrado or '${' in encontrado.group(1):
        sys.exit('prueba_6b.js ha cambiado: no encuentro «const conectorSimulado = `…`;» (sin ${…}).')
    conector = await nav.evaluar('`' + encontrado.group(1) + '`')
    return base, conector


# ---------------------------------------------------------------------------
# Etapa 6c: Canvas leído de Google Calendar (portada de entrega/archivo/etapa-6/canvas/prueba_canvas.js; todo inventado)
# ---------------------------------------------------------------------------

CURSO_CANVAS_A = '1-GRUPO10AB26 - 02 Música'
CURSO_CANVAS_B = '1CSGR26 - Curso de Inventos (Lunes)'


def evento_google(id_evento, resumen, inicio, **extra):
    return {'id': id_evento, 'summary': resumen, 'start': inicio, 'status': 'confirmed', **extra}


PAGINAS_CANVAS_EJEMPLO = [
    [evento_google('_aaa1', f'Práctica Uno [{CURSO_CANVAS_A}]', {'dateTime': '2026-11-10T04:59:00Z', 'timeZone': 'UTC'},
                   description='Repositorios asignados: Alumno Falso Primero, Revisora Falsa Segunda'),
     evento_google('_aaa2', f'Entregable Dos · Cosas [{CURSO_CANVAS_B}]', {'dateTime': '2026-11-10T22:55:00Z', 'timeZone': 'UTC'}),
     evento_google('_aaa3', f'Práctica de aula [{CURSO_CANVAS_A}]', {'date': '2026-10-20'}),
     evento_google('_aaa4', 'Cancelado [x]', {'date': '2026-11-12'}, status='cancelled')],
    [evento_google('_bbb1', 'Sin curso entre corchetes', {'dateTime': '2026-11-20T10:00:00Z'}),
     {'id': '_bbb2', 'start': {'date': '2026-11-21'}, 'status': 'confirmed'}]]
CALENDARIOS_EJEMPLO = [{'id': 'principal@ejemplo.test', 'summary': 'principal@ejemplo.test', 'timeZone': 'Europe/Madrid'},
                       {'id': 'abc123@import.calendar.test', 'summary': 'Calendario (Canvas) Persona Inventada', 'timeZone': 'UTC'},
                       # Desde la 6d, «Sincronizar ahora» también escribe aquí (en las pruebas de la 6c, solo para que esa fase vaya bien)
                       {'id': 'panel@ejemplo.test', 'summary': 'Panel de tareas', 'timeZone': 'Europe/Madrid'}]


def js_conector_google(calendarios=None, paginas=None):
    """Conector de Google Calendar simulado: list_calendars y list_events (por páginas), con fallos a voluntad
    (window.__google.fallo = código; window.__google.fallosPasajeros = n). Las demás llamadas pasan al conector de antes."""
    return f'''
(() => {{
  window.__google = {{ llamadas: [], calendarios: {json.dumps(calendarios or CALENDARIOS_EJEMPLO, ensure_ascii=False)},
    paginas: {json.dumps(paginas or PAGINAS_CANVAS_EJEMPLO, ensure_ascii=False)}, fallo: null, fallosPasajeros: 0 }};
  const respuesta = (p) => ({{ content: [{{ type: 'text', text: JSON.stringify(p) }}], payload: p }});
  const antes = window.claude.use;
  let otro = null;
  const mcp = {{ async callTool(servidor, herramienta, entrada) {{
    if (servidor !== 'Google Calendar' && otro) return otro.callTool(servidor, herramienta, entrada);
    window.__google.llamadas.push({{ servidor, herramienta, entrada: JSON.parse(JSON.stringify(entrada)) }});
    if (window.__google.fallo) {{ const e = new Error('fallo'); e.code = window.__google.fallo; throw e; }}
    if (window.__google.fallosPasajeros > 0) {{ window.__google.fallosPasajeros--; const e = new Error('pasajero'); e.code = 'server_unavailable'; e.retryable = true; e.retryAfterMs = 10; throw e; }}
    if (herramienta === 'list_calendars') return respuesta({{ calendars: window.__google.calendarios }});
    // Calendario «Panel de tareas» (6d): guarda lo que se escribe en él; escribir en cualquier otro es un error
    if (entrada && entrada.calendarId === 'panel@ejemplo.test') {{
      const panel = (window.__google.panel = window.__google.panel || []);
      if (herramienta === 'list_events') return respuesta(panel.length ? {{ events: panel }} : {{}});
      if (herramienta === 'create_event') {{ const e = {{ id: 'panel-' + panel.length, summary: entrada.summary, description: entrada.description,
        start: {{ date: entrada.startTime.slice(0, 10) }}, status: 'confirmed', created: '2026-11-06T10:00:00Z' }}; panel.push(e); return respuesta(e); }}
      if (herramienta === 'update_event') return respuesta({{ id: entrada.eventId }});
      if (herramienta === 'delete_event') {{ window.__google.panel = panel.filter((e) => e.id !== entrada.eventId); return respuesta({{ id: entrada.eventId, status: 'cancelled' }}); }}
    }}
    if (herramienta === 'list_events') {{
      if (window.__google.pausa) await window.__google.pausa;   // La prueba la suelta cuando quiere (window.__google.soltar)
      const n = entrada.pageToken ? Number(entrada.pageToken) : 0;
      return respuesta({{ events: window.__google.paginas[n] || [], ...(n + 1 < window.__google.paginas.length ? {{ nextPageToken: String(n + 1) }} : {{}}) }});
    }}
    throw new Error('herramienta no esperada: ' + herramienta);
  }} }};
  window.claude.use = async (n) => {{
    if (n !== 'mcp') return antes(n);
    if (window.__sinMcp) return null;
    otro = await antes(n);
    return mcp;
  }};
}})();
'''


async def abrir_pestana_canvas(navegador_cdp, url, guiones):
    """Abre una pestaña aislada en la zona Europe/Madrid con esos guiones y espera al panel con la base de claude.ai."""
    pestana, conexion, contexto = await abrir_pestana_aislada(navegador_cdp, url + '#hoy', guiones)
    await pestana.enviar('Emulation.setTimezoneOverride', timezoneId='Europe/Madrid')
    await esperar_panel_listo(pestana, url)
    # Se recarga ya con la zona horaria puesta. La marca del documento viejo dice cuándo ha llegado el nuevo: sin
    # ella, la recarga podía llegar tarde y vaciar la página a mitad de la prueba
    await pestana.evaluar('window.__documentoViejo = true; 0')
    await pestana.enviar('Page.reload')
    await esperar_hasta(pestana, '!window.__documentoViejo', ESPERA_PANEL_LISTO_MS)
    await esperar_panel_listo(pestana, url)
    return pestana, conexion, contexto


def errores_canvas(pestana):
    """Errores de la pestaña, sin el aviso esperado de una lectura fallida (que no lleva datos)."""
    return [e for e in pestana.errores_js + pestana.errores_consola
            if 'ERR_TUNNEL' not in str(e) and not str(e).startswith('No se ha podido leer Canvas con el conector.')]


async def pulsar_sincronizar_ahora(pestana):
    """Pulsa «Sincronizar ahora» y devuelve el texto del aviso cuando llega ('' si no llega)."""
    await pestana.evaluar('document.querySelector("#notificacion-texto").textContent = ""; document.querySelector("#boton-sincronizar").click(); 0')
    await esperar_hasta(pestana, 'document.querySelector("#notificacion-texto").textContent !== ""', 15000)
    return await pestana.evaluar('document.querySelector("#notificacion-texto").textContent')

# ---------------------------------------------------------------------------
# Barra de progreso al sincronizar (38-barra-sincronizacion.js), con reloj simulado
# ---------------------------------------------------------------------------

JS_RELOJ_SIMULADO_BARRA = '''window.__t = 0; window.__despues = [];
    relojBarra = { ahora: () => window.__t, cadaIntervalo: () => 1, pararIntervalo: () => {}, despues: (f) => window.__despues.push(f) }; 0'''
JS_ESTADO_BARRA = '''(c => {
    const p = document.querySelector("#barra-sincronizacion-progreso"), r = document.querySelector("#barra-sincronizacion-relleno");
    const color = (v) => (e => (e.style.backgroundColor = v, getComputedStyle(e).backgroundColor))(document.body.appendChild(document.createElement("i")));
    const cerrar = document.querySelector("#barra-sincronizacion-cerrar");
    return c ? { visible: c.getClientRects().length > 0, rol: p?.getAttribute("role"), valor: Number(p?.getAttribute("aria-valuenow")),
      texto: document.querySelector("#barra-sincronizacion-texto")?.textContent, fallo: c.classList.contains("barra-sincronizacion-fallo"),
      icono: document.querySelector("#barra-sincronizacion-icono")?.getClientRects().length > 0,
      cerrar: cerrar && cerrar.getClientRects().length > 0 ? cerrar.getBoundingClientRect().height : 0,
      relleno: r ? getComputedStyle(r).backgroundColor : null, azul: color("var(--azul)"), naranja: color("var(--naranja)") } : null;
})(document.querySelector("#barra-sincronizacion"))'''


async def abrir_pestana_aislada(navegador_cdp, url, guiones):
    """Abre una pestaña en un contexto nuevo de Chrome (su propio localStorage, como un newContext de Playwright),
    con esos guiones antes de cargar la página. Devuelve (Navegador de la pestaña, conexión, id del contexto)."""
    contexto = (await navegador_cdp.enviar('Target.createBrowserContext'))['browserContextId']
    objetivo = (await navegador_cdp.enviar('Target.createTarget', url='about:blank', browserContextId=contexto))['targetId']
    objetivos = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json'))
    direccion = next(o['webSocketDebuggerUrl'] for o in objetivos if o['id'] == objetivo)
    conexion = await websockets.connect(direccion, max_size=50_000_000)
    pestana = Navegador(conexion)
    for dominio in ('Runtime.enable', 'Page.enable', 'Log.enable'):
        await pestana.enviar(dominio)
    for guion in guiones:
        await pestana.enviar('Page.addScriptToEvaluateOnNewDocument', source=guion)
    # Sin espera fija: quien la abre espera a que el panel esté listo (esperar_panel_listo)
    await pestana.enviar('Page.navigate', url=url)
    return pestana, conexion, contexto


async def esperar_hasta(nav, expresion, maximo_ms):
    """Repite la expresión hasta que dé verdadero o pase el tiempo (como waitForFunction); devuelve si llegó."""
    for _ in range(maximo_ms // 100):
        try:
            if await nav.evaluar(expresion):
                return True
        except RuntimeError:
            pass
        await nav.esperar(100)
    return False


ESPERA_PANEL_LISTO_MS = 30000  # Tope generoso: solo se agota si el panel no llega a cargar


async def esperar_panel_listo(pestana, url):
    """Espera a que la pestaña haya cargado el panel de esa dirección, con la base de claude.ai (origenDatos) y el
    almacén respondiendo; si no llega, para con un error claro en vez de seguir consultando una página a medio cargar."""
    listo = await esperar_hasta(pestana, f'''(location.href.startsWith({json.dumps(url)}) && document.readyState === "complete"
        && typeof origenDatos !== "undefined" && origenDatos === "claude-db" && typeof store !== "undefined")
        ? store.list("tasks").then(() => true) : false''', ESPERA_PANEL_LISTO_MS)
    if not listo:
        raise RuntimeError(f'La pestaña aislada no tiene el panel listo tras {ESPERA_PANEL_LISTO_MS // 1000} s: {url}')


async def poner_tamano(nav, tamano):
    await nav.evaluar(f'aplicarTamanoTexto({tamano})')
    await nav.esperar(300)


def guion_fecha_simulada(fecha):
    """Devuelve el JavaScript que hace que «new Date()» y «Date.now()» den esa fecha (a las 10:00, con el reloj corriendo)."""
    return f'''(() => {{
        const Real = Date;
        const desfase = new Real("{fecha}T10:00:00").getTime() - Real.now();
        class FechaSimulada extends Real {{
            constructor(...valores) {{ if (valores.length === 0) super(Real.now() + desfase); else super(...valores); }}
            static now() {{ return Real.now() + desfase; }}
        }}
        window.Date = FechaSimulada;
    }})();'''


# ---------------------------------------------------------------------------
# Teclas de verdad (estaban en prueba_nucleo.py; desde M-09 también las usa Estudios)
# ---------------------------------------------------------------------------

async def pulsar_tecla_que_acciona(nav, tecla):
    """Pulsa Intro o Espacio de verdad sobre el elemento con el foco (como lo hace un teclado)."""
    if tecla == 'Enter':
        teclas = [('keyDown', dict(key='Enter', code='Enter', windowsVirtualKeyCode=13, text='\r')),
                  ('keyUp', dict(key='Enter', code='Enter', windowsVirtualKeyCode=13))]
    else:
        teclas = [('keyDown', dict(key=' ', code='Space', windowsVirtualKeyCode=32, text=' ')),
                  ('keyUp', dict(key=' ', code='Space', windowsVirtualKeyCode=32))]
    for tipo, datos in teclas:
        await nav.enviar('Input.dispatchKeyEvent', type=tipo, **datos)
    await nav.esperar(300)


async def pulsar_tecla(nav, tecla, codigo):
    """Pulsa una tecla de verdad (keyDown + keyUp) sobre el elemento con el foco."""
    for tipo in ('rawKeyDown', 'keyUp'):
        await nav.enviar('Input.dispatchKeyEvent', type=tipo, key=tecla, code=tecla, windowsVirtualKeyCode=codigo)
    await nav.esperar(500)


async def abrir_subpestana_estudios(nav, subpestana, espera=500):
    """Estudios se reparte en subpestañas: antes de mirar un bloque se abre la suya."""
    await nav.evaluar(f'location.hash = "#estudios/{subpestana}"; 0')
    await nav.esperar(espera)
