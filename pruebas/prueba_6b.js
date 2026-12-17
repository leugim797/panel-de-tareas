// Prueba de la 6b: lectura del Excel con un conector simulado (Microsoft 365), siempre solo lectura.
const { chromium } = require('playwright');
const http = require('http'); const fs = require('fs'); const path = require('path');
const CARPETA = __dirname;
const fichero = process.argv[2] || 'index_6b.html';
const baseSimulada = require('./base_simulada.js');

// El conector simulado. Los datos son inventados, con la misma forma que devuelve el real.
const conectorSimulado = `
(() => {
  window.__mcp = { llamadas: [], hoja: null, fallos: [], buscar: null };
  const hojaAgenda = [
    'Workbook: 8 worksheets. Cell values are tab-separated rows; "Formulas" lists formula cells by source (which can differ from the displayed value).',
    'Worksheets (startPage and endPage select them by these numbers):', '1. Ayuda', '2. Agenda', '3. Otra',
    'This read covers sheet 2.', '',
    '## Sheet: Agenda — 12 rows × 6 columns (A1:F12)',
    'Asignatura\\tAsunto\\tFecha\\tDías que faltan\\t\\tUnidades',
    'Matemáticas\\tTest de prueba A\\t03/11/2026\\t1\\t\\tUnidad',
    'biología\\tEntrega de prueba B\\t13/11/2026\\t11\\t\\t',
    'Matemáticas\\tTarea ya pasada\\t30/10/2026\\tYa pasó\\t\\t',
    '\\t\\t\\tYa pasó\\t\\t', '\\t\\t\\tYa pasó\\t\\t',
    'biología\\tFila sin fecha\\t\\t\\t\\t',
    'Formulas:', 'D2: =IF(C2-TODAY()>0,C2-TODAY(),"Ya pasó")', 'D3: =IF(C3-TODAY()>0,C3-TODAY(),"Ya pasó")'
  ].join('\\n');
  // Como la respuesta real: un objeto JSON por fichero y, al final, { totalResultCount }. Todo inventado.
  const fichero = (id, nombre, guardado) => ({ uri: 'file:///b!x/' + id, driveId: 'b!x', content: 'Texto inventado', isPartialContent: true,
    id, name: nombre, summary: 'Resumen inventado', webUrl: 'https://ejemplo.org/fichero', downloadUrl: null, size: null,
    lastModifiedDateTime: guardado, offset: 0 });
  const busqueda = [fichero('ID0', 'Otro libro.xlsx', '2026-11-01T10:00:00.000Z'),
                    fichero('ID1', 'Espacio de prueba 2026.xlsx', '2026-11-02T10:00:00.000Z')];
  const mcp = {
    async callTool(servidor, herramienta, entrada) {
      window.__mcp.llamadas.push({ servidor, herramienta, entrada: JSON.parse(JSON.stringify(entrada)) });
      const fallo = window.__mcp.fallos.shift();
      if (fallo) { const e = new Error(fallo.message || 'fallo'); Object.assign(e, fallo); throw e; }
      if (servidor !== 'Microsoft 365') { const e = new Error('no'); e.code = 'server_not_connected'; throw e; }
      if (herramienta === 'sharepoint_search') {
        const lista = window.__mcp.buscar === 'vacio' ? [] : (window.__mcp.ficheros || busqueda);
        const texto = [...lista, { totalResultCount: lista.length }].map((objeto) => JSON.stringify(objeto)).join('\\n');
        return { content: [{ type: 'text', text: texto }], payload: texto };
      }
      if (herramienta === 'read_resource') {
        const texto = window.__mcp.hoja || hojaAgenda;
        return { content: [{ type: 'text', text: texto }], payload: texto };
      }
      const e = new Error('herramienta desconocida'); e.code = 'not_in_manifest'; throw e;
    }
  };
  const usarAntes = window.claude.use;
  window.claude.use = async (n) => (n === 'mcp' && !window.__sinMcp ? mcp : usarAntes(n));
})();
`;

function servidor() {
  return new Promise((resolver) => {
    const s = http.createServer((req, res) => {
      const ruta = path.join(CARPETA, decodeURIComponent(req.url.split('?')[0]).replace(/^\//, '') || fichero);
      fs.readFile(ruta, (err, datos) => { if (err) { res.writeHead(404); res.end(); return; } res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' }); res.end(datos); });
    });
    s.listen(0, () => resolver(s));
  });
}
let fallos = 0;
function comprobar(d, c, det = '') { if (!c) { fallos++; console.log('  FALLO:', d, det); } else console.log('  ok:', d); }

(async () => {
  const s = await servidor();
  const url = `http://localhost:${s.address().port}/${fichero}`;
  const navegador = await chromium.launch();
  const errores = [];
  const nueva = async (conMcp = true) => {
    const ctx = await navegador.newContext();
    await ctx.addInitScript(baseSimulada);
    await ctx.addInitScript(conectorSimulado);
    if (!conMcp) await ctx.addInitScript('window.__sinMcp = true;');
    const p = await ctx.newPage();
    p.on('pageerror', (e) => errores.push(e.message));
    p.on('console', (m) => { if (m.type() === 'error' && !m.text().includes('ERR_TUNNEL') && !m.text().includes('No se ha podido leer el Excel')) errores.push(m.text()); });
    p.on("console", (m) => { if (process.env.DBG) console.log("C:", m.text().slice(0,300)); });
    await p.goto(url + "#hoy");
    await p.waitForFunction(() => typeof origenDatos !== 'undefined' && origenDatos === 'claude-db', null, { timeout: 15000 }).catch(() => {});
    await p.evaluate(async () => { await store.list('tasks'); });
    return p;
  };
  const motivo = (p) => p.evaluate(async () => (await fuentes.estado()).excel);

  console.log('Escenario 1: sin nombre de fichero');
  const A = await nueva();
  await A.waitForFunction(async () => (await fuentes.estado()).excel.motivo?.includes('nombre del fichero'), null, { timeout: 5000 }).catch(() => {});
  let e = await motivo(A);
  comprobar('sin nombre: Excel no disponible y dice qué falta', !e.disponible && /nombre del fichero/.test(e.motivo), JSON.stringify(e));
  let r = await A.evaluate(() => fuentes.leerExcel({}));
  comprobar('leerExcel sin nombre devuelve ok:false y no llama al conector', !r.ok && (await A.evaluate(() => window.__mcp.llamadas.length)) === 0);

  console.log('Escenario 2: lectura normal');
  await A.evaluate(() => guardarAjuste({ nombreExcel: 'Espacio de prueba 2026' }));
  e = await motivo(A);
  comprobar('con nombre: Excel disponible', e.disponible === true);
  r = await A.evaluate(() => fuentes.leerExcel({}));
  comprobar('lee la Agenda: ok', r.ok, JSON.stringify(r));
  comprobar('4 filas válidas (la cabecera, las vacías y las fórmulas no cuentan)', r.filas.length === 4, JSON.stringify(r.filas));
  comprobar('fecha dd/mm/aaaa → ISO', r.filas[0].fecha === '2026-11-03' && r.filas[1].fecha === '2026-11-13');
  comprobar('la fila sin fecha se conserva con fecha null', r.filas[3].titulo === 'Fila sin fecha' && r.filas[3].fecha === null);
  const llamadas = await A.evaluate(() => window.__mcp.llamadas);
  comprobar('busca con sharepoint_search y fileType xlsx', llamadas[0].herramienta === 'sharepoint_search' && llamadas[0].entrada.fileType === 'xlsx' && llamadas[0].entrada.query === 'Espacio de prueba 2026');
  comprobar('elige el fichero cuyo nombre coincide (no el primero)', llamadas[1].entrada.uri === 'file:///b!x/ID1', JSON.stringify(llamadas[1]));
  comprobar('lee SOLO la hoja 2 (startPage = endPage = 2)', llamadas[1].herramienta === 'read_resource' && llamadas[1].entrada.startPage === 2 && llamadas[1].entrada.endPage === 2);
  comprobar('solo usa herramientas de lectura', llamadas.every((l) => ['sharepoint_search', 'read_resource'].includes(l.herramienta)));
  await A.evaluate(() => fuentes.leerExcel({}));
  const n = await A.evaluate(() => window.__mcp.llamadas.filter((l) => l.herramienta === 'sharepoint_search').length);
  comprobar('la segunda lectura no vuelve a buscar el fichero', n === 1, String(n));

  console.log('Escenario 3: sincronizar de verdad');
  const antes = await A.evaluate(async () => (await store.list('tasks')).length);
  const resumen = await A.evaluate(() => leerYSincronizar(FUENTE_EXCEL, {}));
  const despues = await A.evaluate(async () => (await store.list('tasks')).length);
  comprobar('leerYSincronizar con el conector crea tareas', !!resumen && despues > antes, `${antes} → ${despues}`);

  console.log('Escenario 4: cosas que salen mal');
  await A.evaluate(() => { window.__mcp.hoja = 'Workbook: x\n## Sheet: Prácticas — 3 rows × 2 columns (A1:B3)\na\tb'; });
  r = await A.evaluate(() => fuentes.leerExcel({}));
  comprobar('si la hoja no es Agenda, no se lee y se explica', !r.ok && /no es «Agenda»/.test(r.motivo), JSON.stringify(r));
  await A.evaluate(() => { window.__mcp.hoja = null; window.__mcp.fallos = [{ code: 'needs_reauth' }]; });
  r = await A.evaluate(() => fuentes.leerExcel({}));
  comprobar('needs_reauth → pide reconectar', !r.ok && /volver a conectar/.test(r.motivo), JSON.stringify(r));
  await A.evaluate(() => { window.__mcp.fallos = [{ code: 'server_unavailable', retryable: true, retryAfterMs: 20 }]; window.__mcp.llamadas = []; });
  r = await A.evaluate(() => fuentes.leerExcel({}));
  const reint = await A.evaluate(() => window.__mcp.llamadas.length);
  comprobar('un fallo pasajero se reintenta una vez y sale bien (busca, reintenta, lee)', r.ok && reint === 3, `${r.ok} ${reint}`);
  await A.evaluate(() => { window.__mcp.fallos = [{ code: 'server_unavailable', retryable: true, retryAfterMs: 20 }, { code: 'server_unavailable', retryable: true, retryAfterMs: 20 }]; window.__mcp.llamadas = []; });
  r = await A.evaluate(() => fuentes.leerExcel({}));
  comprobar('si falla dos veces, no sigue (un solo reintento) y avisa', !r.ok && (await A.evaluate(() => window.__mcp.llamadas.length)) === 2 && /no responde/.test(r.motivo), JSON.stringify(r));
  await A.evaluate(() => { window.__mcp.fallos = [{ code: 'tool_error', message: 'Archivo bloqueado' }]; });
  r = await A.evaluate(() => fuentes.leerExcel({}));
  comprobar('tool_error enseña lo que dijo el conector', !r.ok && /Archivo bloqueado/.test(r.motivo), r.motivo);
  await A.evaluate(() => { window.__mcp.buscar = 'vacio'; guardarAjuste({ nombreExcel: 'No existe' }); });
  await A.evaluate(() => leerAjustes());
  r = await A.evaluate(() => fuentes.leerExcel({}));
  comprobar('si no encuentra el fichero lo dice', !r.ok && /No he encontrado ese fichero/.test(r.motivo), JSON.stringify(r));
  await A.evaluate(async () => { window.__mcp.buscar = null; window.__mcp.llamadas = []; await guardarAjuste({ nombreExcel: 'file:///b!directo/IDX' }); });
  r = await A.evaluate(() => fuentes.leerExcel({}));
  const directa = await A.evaluate(() => window.__mcp.llamadas.map((l) => l.herramienta));
  comprobar('si el ajuste ya es una dirección file:///, no busca', r.ok && directa.length === 1 && directa[0] === 'read_resource', JSON.stringify(directa));

  console.log('Escenario 5: texto pegado sigue funcionando');
  await A.evaluate(() => { window.__mcp.llamadas = []; });
  r = await A.evaluate(() => fuentes.leerExcel({ texto: 'Matemáticas\tPegado a mano\t05/11/2026' }));
  comprobar('con texto pegado lee el texto y no llama al conector', r.ok && r.filas.length === 1 && (await A.evaluate(() => window.__mcp.llamadas.length)) === 0);

  console.log('Escenario 6: Ajustes');
  await A.evaluate(() => { location.hash = '#ajustes/fuentes'; });
  await A.waitForSelector('#nombre-excel', { timeout: 5000 }).catch(() => {});
  comprobar('el campo del nombre existe en Ajustes › Fuentes y copias', await A.locator('#nombre-excel').count() === 1);
  await A.fill('#nombre-excel', '  Mi libro de prueba  ');
  await A.click('#form-enlaces button[type=submit]');
  await A.waitForTimeout(300);
  comprobar('guardar el formulario guarda el nombre (sin espacios sobrantes)', (await A.evaluate(async () => (await leerAjustes()).nombreExcel)) === 'Mi libro de prueba');
  comprobar('los enlaces siguen guardándose', await A.evaluate(async () => typeof (await leerAjustes()).enlaces === 'object'));

  console.log('Escenario 7: sin conector (fuera de claude.ai o sin permiso)');
  const B = await nueva(false);
  await B.waitForTimeout(400);
  e = await motivo(B);
  comprobar('sin mcp sigue el adaptador manual', !e.disponible && /Sin conector/.test(e.motivo), JSON.stringify(e));
  r = await B.evaluate(() => fuentes.leerExcel({ texto: 'Matemáticas\tA mano\t05/11/2026' }));
  comprobar('y lo pegado a mano se lee', r.ok && r.filas.length === 1);

  comprobar('sin errores en la consola', errores.length === 0, JSON.stringify(errores));
  await navegador.close(); s.close();
  console.log(fallos === 0 ? '\nTODO BIEN' : `\n${fallos} FALLOS`);
  process.exit(fallos ? 1 : 0);
})();
