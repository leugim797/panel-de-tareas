// Prueba del lector de prácticas: solo la fila del usuario. Todos los nombres son inventados.
const { chromium } = require('playwright');
const http = require('http'); const fs = require('fs'); const path = require('path');
const CARPETA = __dirname;
const fichero = process.argv[2] || 'index_practicas.html';
const baseSimulada = require('./base_simulada.js');

const NOMBRES_AJENOS = ['Alumno Uno Primero', 'Prueba Dos, Ana', 'Revisor Falso', 'Otra Revisora Falsa'];
function hoja(titulo, filaMia) {
  return [
    'Workbook: 8 worksheets. Cell values are tab-separated rows.', 'Worksheets:', '1. Ayuda', '2. Agenda', '3. Prácticas X', 'This read covers one sheet.', '',
    `## Sheet: ${titulo} — 6 rows × 12 columns (A1:L6)`,
    ['Número', 'Positivos', 'Allumnos', 'Práctica 01_01_01 - 07/10/2026', 'Revisado por', 'Práctica 01_01_02 - 9/11/2026', 'Revisado por',
     'Práctica 01_01_03- 16/11/2026', 'Revisado por', 'Práctica 1 - 25/09/2033', 'Revisado por', 'Práctica 1 - 25/09/2034'].join('\t'),
    ['1', '0,3', 'Alumno Uno Primero', 'La he terminado', 'Revisor Falso', 'La he terminado', 'Revisor Falso', 'No he empezado', '', 'No he empezado', '', 'No he empezado'].join('\t'),
    ['2', '0,1', 'Prueba Dos, Ana ', 'La he terminado', 'Otra Revisora Falsa', 'Necesito ayuda', '', 'No he empezado', '', 'No he empezado', '', 'No he empezado'].join('\t'),
    filaMia.join('\t'),
    '[1 empty row]',
    ['', '', 'Terminadas/Revisadas', '3', '2', '1', '1', '0', '0', '0', '-1', '0'].join('\t'),
    'Formulas:', 'B2: =COUNTIF($E$1:$AT$18,C2)*0.05'
  ].join('\n');
}
const FILA_MIA = ['3', '0,2', 'Usuario Prueba Mio', 'La he terminado', 'Revisor Falso', 'La estoy terminando', '', 'No he empezado', '', 'No he empezado', '', 'No he empezado'];
const FILA_MIA2 = ['3', '0,2', 'Usuario Prueba Mio', 'La he terminado', '', 'La he terminado', 'Revisor Falso', 'No he empezado', '', 'No he empezado', '', 'No he empezado'];

const conector = `
(() => {
  window.__mcp = { llamadas: [], hojas: {}, };
  window.__mcp.hojas[3] = ${JSON.stringify(hoja('Prácticas LYL', FILA_MIA))};
  window.__mcp.hojas[4] = ${JSON.stringify(hoja('Prácticas Matemáticas', FILA_MIA2))};
  const mcp = { async callTool(servidor, herramienta, entrada) {
    window.__mcp.llamadas.push({ servidor, herramienta, entrada: JSON.parse(JSON.stringify(entrada)) });
    if (herramienta === 'sharepoint_search') { const l = [{ name: 'Libro de prueba.xlsx', uri: 'file:///b!x/ID1' }]; return { content: [{ type: 'text', text: JSON.stringify(l) }], payload: l }; }
    const t = window.__mcp.hojas[entrada.startPage] || 'nada';
    return { content: [{ type: 'text', text: t }], payload: t };
  } };
  const antes = window.claude.use;
  window.claude.use = async (n) => (n === 'mcp' && !window.__sinMcp ? mcp : antes(n));
})();
`;
function servidor() { return new Promise((r) => { const s = http.createServer((q, res) => { const ruta = path.join(CARPETA, decodeURIComponent(q.url.split('?')[0]).replace(/^\//, '') || fichero);
  fs.readFile(ruta, (e, d) => { if (e) { res.writeHead(404); res.end(); return; } res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' }); res.end(d); }); }); s.listen(0, () => r(s)); }); }
let fallos = 0; const comprobar = (d, c, det = '') => { if (!c) { fallos++; console.log('  FALLO:', d, det); } else console.log('  ok:', d); };

(async () => {
  const s = await servidor(); const url = `http://localhost:${s.address().port}/${fichero}`;
  const nav = await chromium.launch(); const errores = []; const consola = [];
  const ctx = await nav.newContext(); await ctx.addInitScript(baseSimulada); await ctx.addInitScript(conector);
  const A = await ctx.newPage();
  A.on('pageerror', (e) => errores.push(e.message));
  A.on('console', (m) => { consola.push(m.text()); if (m.type() === 'error' && !m.text().includes('ERR_TUNNEL')) errores.push(m.text()); });
  await A.goto(url + '#hoy');
  await A.waitForFunction(() => typeof origenDatos !== 'undefined' && origenDatos === 'claude-db', null, { timeout: 15000 });
  await A.evaluate(async () => { await store.list('tasks'); });
  await A.waitForFunction(async () => (await fuentes.estado()).excel.motivo?.includes('nombre del fichero'), null, { timeout: 8000 }).catch(() => {});

  console.log('Sin nombres guardados');
  let r = await A.evaluate(() => fuentes.leerPracticas());
  comprobar('sin nombre del fichero: ok false y lo explica', !r.ok && /nombre del fichero/.test(r.motivo), JSON.stringify(r));
  await A.evaluate(() => guardarAjuste({ nombreExcel: 'Libro de prueba' }));
  r = await A.evaluate(() => fuentes.leerPracticas());
  comprobar('sin tu nombre: ok false y lo explica, sin llamar al conector', !r.ok && /Tu nombre|tu nombre/.test(r.motivo) && (await A.evaluate(() => window.__mcp.llamadas.length)) === 0, JSON.stringify(r));

  console.log('Lectura de tu fila');
  await A.evaluate(() => guardarAjuste({ nombreAlumnoExcel: 'Mio Usuario Prueba' }));   // otro orden, sin coma
  r = await A.evaluate(() => fuentes.leerPracticas());
  comprobar('lee con tu nombre en otro orden', r.ok, JSON.stringify(r));
  comprobar('3 prácticas por hoja (6 en total): se saltan las de relleno de 2033 y 2034', r.practicas.length === 6, String(r.practicas.length));
  const lm = r.practicas.filter((p) => p.asignatura === 'Lengua y Literatura');
  const pr = r.practicas.filter((p) => p.asignatura === 'Matemáticas');
  comprobar('asignatura según la hoja (3 = Lengua y Literatura, 4 = Matemáticas)', lm.length === 3 && pr.length === 3);
  comprobar('título, código y fecha ISO (también con día de una cifra y sin espacio antes del guion)',
    lm[0].titulo === 'Práctica 01_01_01' && lm[0].codigo === '01_01_01' && lm[0].fecha === '2026-10-07' &&
    lm[1].fecha === '2026-11-09' && lm[2].titulo === 'Práctica 01_01_03' && lm[2].fecha === '2026-11-16', JSON.stringify(lm));
  comprobar('«La he terminado» = hecha; otro texto = pendiente con su texto',
    lm[0].hecha === true && lm[1].hecha === false && lm[1].texto === 'La estoy terminando' && lm[2].texto === 'No he empezado');
  comprobar('corregida según la celda de al lado (con nombre = sí, vacía = no)',
    lm[0].corregida === true && lm[1].corregida === false && pr[0].corregida === false && pr[1].corregida === true);
  const texto = JSON.stringify(r);
  comprobar('ningún nombre de compañero ni de revisor sale en el resultado', NOMBRES_AJENOS.every((n) => !texto.includes(n)), texto.slice(0, 200));
  comprobar('el resultado no incluye tu propio nombre', !texto.includes('Usuario Prueba Mio'));
  const llamadas = await A.evaluate(() => window.__mcp.llamadas);
  const lecturas = llamadas.filter((l) => l.herramienta === 'read_resource');
  comprobar('solo lee las hojas 3 y 4, una a una', lecturas.length === 2 && lecturas.every((l) => l.entrada.startPage === l.entrada.endPage) &&
    lecturas.map((l) => l.entrada.startPage).sort().join() === '3,4', JSON.stringify(lecturas));
  comprobar('solo usa herramientas de lectura', llamadas.every((l) => ['sharepoint_search', 'read_resource'].includes(l.herramienta)));
  comprobar('la consola no contiene nombres de compañeros', NOMBRES_AJENOS.every((n) => consola.every((c) => !c.includes(n))));

  console.log('Cosas que salen mal');
  await A.evaluate(() => guardarAjuste({ nombreAlumnoExcel: 'Alguien Que No Está' }));
  r = await A.evaluate(() => fuentes.leerPracticas());
  comprobar('si tu nombre no está, lo dice por hoja y no devuelve nada', !r.ok && /No encuentro tu nombre/.test(r.motivo) && r.practicas.length === 0, JSON.stringify(r));
  await A.evaluate(async () => { await guardarAjuste({ nombreAlumnoExcel: 'Usuario Prueba Mio' }); window.__mcp.hojas[3] = '## Sheet: Agenda — 3 rows × 2 columns (A1:B3)\na\tb'; });
  r = await A.evaluate(() => fuentes.leerPracticas());
  comprobar('si una hoja no es de prácticas, se lee la otra y se avisa', r.ok && r.practicas.length === 3 && r.avisos.length === 1 && /no es de prácticas/.test(r.avisos[0]), JSON.stringify(r));

  console.log('Ajustes');
  await A.evaluate(() => { location.hash = '#ajustes/fuentes'; });
  await A.waitForSelector('#nombre-alumno-excel', { timeout: 5000 }).catch(() => {});
  comprobar('el campo «Tu nombre en el Excel» existe', await A.locator('#nombre-alumno-excel').count() === 1);
  await A.fill('#nombre-alumno-excel', '  Otro Nombre Prueba  ');
  await A.click('#form-enlaces button[type=submit]'); await A.waitForTimeout(300);
  comprobar('se guarda sin espacios sobrantes', (await A.evaluate(async () => (await leerAjustes()).nombreAlumnoExcel)) === 'Otro Nombre Prueba');
  comprobar('y el nombre del fichero sigue guardado', (await A.evaluate(async () => (await leerAjustes()).nombreExcel)) === 'Libro de prueba');

  console.log('Sin conector');
  const ctx2 = await nav.newContext(); await ctx2.addInitScript(baseSimulada); await ctx2.addInitScript(conector); await ctx2.addInitScript('window.__sinMcp = true;');
  const B = await ctx2.newPage(); await B.goto(url + '#hoy'); await B.waitForTimeout(800);
  r = await B.evaluate(() => fuentes.leerPracticas());
  comprobar('sin conector: ok false y lo explica', !r.ok && /Sin conector/.test(r.motivo), JSON.stringify(r));

  comprobar('sin errores en la consola', errores.length === 0, JSON.stringify(errores));
  await nav.close(); s.close();
  console.log(fallos === 0 ? '\nTODO BIEN' : `\n${fallos} FALLOS`); process.exit(fallos ? 1 : 0);
})();
