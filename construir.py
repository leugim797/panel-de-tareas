"""Une los ficheros de src/ en un único index.html autocontenido.

El panel se escribe repartido en src/ (un fichero por tema) para que sea fácil de leer y cambiar,
pero se usa como un solo index.html: así se puede abrir con doble clic, servir con
python3 -m http.server o pegar tal cual en un Artifact de Claude.

Uso (desde la carpeta del proyecto):
    python3 construir.py              genera index.html a partir de src/
    python3 construir.py --comprobar  avisa (y sale con error) si index.html no está al día con src/

Las dos formas comprueban además que el index.html conserva la estructura que se usa para
publicarlo en claude.ai (ver comprobar_estructura_publicacion). Si cambia, se para y lo dice.

    python3 construir.py --cruces     lista los cruces entre secciones (JavaScript y CSS) y no genera nada

Al generar y al comprobar se cuentan los cruces: un fichero de una sección que usa un nombre de otra
sección, o el núcleo usando uno de una sección; y en el CSS, una regla de una sección que da formato a piezas
de otro, o una del núcleo que da formato a piezas de una sola sección (ver buscar_cruces_css). Si hay alguno,
se para y no se genera nada (MODO_CRUCES): las reglas están en src/nucleo/CONTRATO.md.

Cómo se une:
- src/pagina.html es el esqueleto HTML. Tiene dos marcas que se sustituyen:
  «/* INCLUIR: estilos */» por todos los .css de las carpetas estilos/ y
  «/* INCLUIR: javascript */» por todos los .js de las carpetas js/.
- Esas carpetas pueden estar en tres sitios: src/ (los ficheros de siempre), src/nucleo/ (lo común) y
  src/secciones/<sección>/ (lo de cada sección: estudios, proyectos, hogar…).
- Los ficheros se unen en orden alfabético de su NOMBRE, estén en la carpeta que estén: por eso empiezan
  por un número (01-, 02-…). Así, mover un fichero a otra carpeta sin cambiarle el nombre no cambia el
  orden (que importa: el CSS de después gana, y el JavaScript usa al cargarse constantes de antes).
  Con dos nombres iguales, va antes el de la ruta menor. Del 20 al 98 queda libre para páginas nuevas;
  los 99- van siempre al final.
- «/* INCLUIR: ejemplo */» se sustituye por datos-ejemplo/ejemplo.json (con «</» escapado) para que «Cargar ejemplo»
  funcione sin leer ficheros.
- Delante de cada fichero se pone un comentario con su nombre, para saber de dónde viene cada trozo.

No necesita nada aparte de Python 3.
"""
import os
import re
import sys

RAIZ_PROYECTO = os.path.dirname(os.path.abspath(__file__))
CARPETA_FUENTES = os.path.join(RAIZ_PROYECTO, 'src')
NOMBRE_PLANTILLA = 'pagina.html'
CARPETA_ESTILOS = 'estilos'
CARPETA_JAVASCRIPT = 'js'
FICHERO_RESULTADO = os.path.join(RAIZ_PROYECTO, 'index.html')

MARCA_ESTILOS = '/* INCLUIR: estilos */'
MARCA_JAVASCRIPT = '/* INCLUIR: javascript */'
MARCA_EJEMPLO = '/* INCLUIR: ejemplo */'
FICHERO_EJEMPLO = os.path.join(RAIZ_PROYECTO, 'datos-ejemplo', 'ejemplo.json')
AVISO_GENERADO = ('<!-- Fichero GENERADO por construir.py a partir de src/. '
                  'No lo edites a mano: cambia src/ y ejecuta «python3 construir.py». -->')
OPCION_COMPROBAR = '--comprobar'

# Estructura que se usa para publicar en claude.ai: se quita todo lo anterior a <title>, el trozo
# «</head>\n<body>\n» y el cierre final. Si algo de esto cambia, la publicación a mano deja de cuadrar.
ETIQUETA_TITULO = '<title>'
CIERRE_TITULO = '</title>'
PASO_CABEZA_A_CUERPO = '</head>\n<body>\n'
CIERRE_FINAL = '</body>\n</html>\n'


# ----- Secciones y cruces (Etapa 7b) -----
NUCLEO = 'núcleo'
CARPETA_NUCLEO = 'nucleo'
CARPETA_SECCIONES = 'secciones'
OPCION_CRUCES = '--cruces'
MODO_AVISAR = 'avisar'  # Se cuentan los cruces y se sigue
MODO_PARAR = 'parar'    # No se genera el index.html si hay alguno
# Desde el final de la Etapa 7b se para. MODO_AVISAR queda por si una reorganización grande necesita pasar por
# pasos intermedios con cruces (como la propia 7b): se cambia aquí y se vuelve a MODO_PARAR al terminar.
MODO_CRUCES = MODO_PARAR
# Lo que se define al principio de una línea (nivel superior del script): function, const, let, var o class
PATRON_DEFINICION = re.compile(r'^(?:async\s+)?(?:function\s*\*?|const|let|var|class)\s+([A-Za-z_$][\w$]*)', re.MULTILINE)
# Solo las funciones de nivel superior: dos con el mismo nombre en un fichero, la segunda pisa a la primera sin avisar
PATRON_FUNCION_SUPERIOR = re.compile(r'^(?:async\s+)?function\s*\*?\s*([A-Za-z_$][\w$]*)\s*\(', re.MULTILINE)
# Cadenas (se dejan como están) o comentarios (se quitan): así «// …» dentro de una dirección no corta la línea
PATRON_CADENA_O_COMENTARIO = re.compile(r'("(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|`(?:\\.|[^`\\])*`)|(/\*[\s\S]*?\*/|//[^\n]*)')
# Cualquier declaración del fichero, también dentro de una función: un nombre así es suyo aunque coincida con el de
# otra sección (por ejemplo, una variable local «nombreAsignatura»)
PATRON_DECLARACION = re.compile(r'\b(?:function\s*\*?|const|let|var|class)\s+([A-Za-z_$][\w$]*)')
# Un nombre usado: no vale «objeto.nombre» (es una propiedad), pero sí «...nombre»
PATRON_NOMBRE_USADO = re.compile(r'(?:(?<=\.\.\.)|(?<![\w$.]))([A-Za-z_$][\w$]*)')


def seccion_de(ruta_relativa):
    """Recibe la ruta de un fichero desde src/ (con «/») y devuelve su sección: 'estudios', 'hoy'… o NUCLEO.
    Lo que está en src/secciones/<sección>/ es de esa sección; todo lo demás (src/js/, src/estilos/,
    src/nucleo/), del núcleo."""
    partes = ruta_relativa.split('/')
    if partes[0] == CARPETA_SECCIONES and len(partes) > 2:
        return partes[1]
    return NUCLEO


def quitar_comentarios(codigo):
    """Devuelve el código JavaScript sin comentarios (las cadenas se quedan)."""
    return PATRON_CADENA_O_COMENTARIO.sub(lambda trozo: trozo.group(1) or ' ', codigo)


def buscar_cruces(ficheros):
    """Recibe {ruta desde src/: código JavaScript} y devuelve (cruces, repetidos).

    cruces: lista de (fichero, su sección, nombre, fichero que lo define, sección de ese fichero) cuando una
    sección usa un nombre de otra sección o el núcleo usa uno de una sección (las secciones sí pueden usar el
    núcleo). repetidos: {nombre: [ficheros]} de lo que se define en más de un fichero o dos veces en el mismo
    (función de nivel superior; el fichero sale repetido).
    Es aproximada: busca palabras, así que un nombre dentro de un texto también cuenta.
    """
    sin_comentarios = {ruta: quitar_comentarios(codigo) for ruta, codigo in ficheros.items()}
    definido_en = {}
    for ruta, codigo in sin_comentarios.items():
        for nombre in dict.fromkeys(PATRON_DEFINICION.findall(codigo)):
            definido_en.setdefault(nombre, []).append(ruta)
    repetidos = {nombre: rutas for nombre, rutas in definido_en.items() if len(rutas) > 1}
    for ruta, codigo in sin_comentarios.items():
        veces = {}
        for nombre in PATRON_FUNCION_SUPERIOR.findall(codigo):
            veces[nombre] = veces.get(nombre, 0) + 1
        for nombre, cuantas in veces.items():
            if cuantas > 1:  # El mismo fichero aparece una vez por cada definición
                repetidos.setdefault(nombre, []).extend([ruta] * cuantas)
    cruces = []
    for ruta, codigo in sin_comentarios.items():
        seccion = seccion_de(ruta)
        propios = set(PATRON_DECLARACION.findall(codigo))
        for nombre in dict.fromkeys(PATRON_NOMBRE_USADO.findall(codigo)):
            rutas = definido_en.get(nombre, [])
            if not rutas or ruta in rutas or nombre in propios:
                continue
            otra = seccion_de(rutas[0])
            if otra != seccion and otra != NUCLEO:
                cruces.append((ruta, seccion, nombre, rutas[0], otra))
    return cruces, repetidos


# ----- Cruces de CSS (Etapa 7b, paso 12) -----
# Una pieza (clase o id) es de quien la pinta: quien la pone en class="…", className = … o classList.add(…) en su
# JavaScript, o en id="…". pagina.html es del núcleo. Lo que se monta por partes (estado-${…}) no se ve: no cuenta.
PATRONES_CLASE_PINTADA = [re.compile(r'class="([^"]*)"'), re.compile(r'className\s*=\s*([^;\n]+)'),
                          re.compile(r'classList\.(?:add|toggle|remove|replace)\(([^)]*)\)')]
PATRON_ID_PINTADO = re.compile(r'\bid="([\w-]+)"')
PATRON_PALABRA = re.compile(r'[A-Za-z_][\w-]*')
# Cada regla de CSS: lo que hay antes de una «{» (los @media también, y se saltan); comentarios fuera
PATRON_SELECTOR_CSS = re.compile(r'([^{}]+)\{')
PATRON_COMENTARIO_CSS = re.compile(r'/\*[\s\S]*?\*/')
# Las clases (.nombre) y los ids (#nombre) de un selector
PATRON_PIEZA_EN_SELECTOR = re.compile(r'[.#]([A-Za-z_][\w-]*)')


def leer_ficheros_estilos(carpeta_fuentes=CARPETA_FUENTES):
    """Devuelve {ruta desde src/: CSS} de todos los .css que se unen en el index.html."""
    return {os.path.relpath(ruta, carpeta_fuentes).replace(os.sep, '/'): leer(ruta)
            for ruta in ficheros_en_orden(carpeta_fuentes, CARPETA_ESTILOS, '.css')}


def piezas_pintadas(ficheros_js, plantilla=''):
    """Recibe {ruta: JavaScript} y el HTML de pagina.html; devuelve {clase o id: {secciones que la pintan}}."""
    duenos = {}
    def apuntar(nombres, seccion):
        for nombre in nombres:
            duenos.setdefault(nombre, set()).add(seccion)
    for ruta, codigo in list(ficheros_js.items()) + [('pagina.html', plantilla)]:
        seccion = seccion_de(ruta) if ruta != 'pagina.html' else NUCLEO
        sin_comentarios = quitar_comentarios(codigo) if ruta != 'pagina.html' else codigo
        for patron in PATRONES_CLASE_PINTADA:
            for valor in patron.findall(sin_comentarios):
                apuntar(PATRON_PALABRA.findall(valor), seccion)
        apuntar(PATRON_ID_PINTADO.findall(sin_comentarios), seccion)
    return duenos


def reglas_css(css):
    """Recibe un CSS y devuelve [(línea, selector)] de cada parte (separada por comas) de cada regla."""
    # Los comentarios se cambian por sus saltos de línea: así los números de línea siguen siendo los del fichero
    limpio = PATRON_COMENTARIO_CSS.sub(lambda comentario: '\n' * comentario.group(0).count('\n'), css)
    partes = []
    for regla in PATRON_SELECTOR_CSS.finditer(limpio):
        selector = regla.group(1)
        if selector.strip().startswith('@'):
            continue
        linea = limpio.count('\n', 0, regla.start(1) + len(selector) - len(selector.lstrip())) + 1
        partes += [(linea, parte.strip()) for parte in selector.split(',') if parte.strip()]
    return partes


def cruce_de_regla(seccion, selector, duenos):
    """Recibe la sección del fichero CSS, un selector y {pieza: secciones que la pintan}; devuelve las secciones
    (o el núcleo) a cuyas piezas da formato sin deber, o un conjunto vacío si no es un cruce."""
    conocidas = [duenos[nombre] for nombre in PATRON_PIEZA_EN_SELECTOR.findall(selector) if nombre in duenos]
    if seccion == NUCLEO:
        # El núcleo da formato a una pieza que solo pinta una sección
        return {seccion_unica for pintan in conocidas if len(pintan) == 1 for seccion_unica in pintan} - {NUCLEO}
    if any(pintan == {seccion} for pintan in conocidas):
        return set()  # Limitada a una pieza solo suya (por ejemplo, .tarjeta-asignatura .boton)
    return set().union(*conocidas) - {seccion}


def buscar_cruces_css(ficheros_css, ficheros_js, plantilla=''):
    """Recibe {ruta: CSS}, {ruta: JavaScript} y pagina.html; devuelve [(fichero, su sección, línea, selector,
    secciones o núcleo a cuyas piezas da formato)]. Es aproximada: solo ve las clases escritas enteras."""
    duenos = piezas_pintadas(ficheros_js, plantilla)
    cruces = []
    for ruta, css in ficheros_css.items():
        seccion = seccion_de(ruta)
        for linea, selector in reglas_css(css):
            otras = cruce_de_regla(seccion, selector, duenos)
            if otras:
                cruces.append((ruta, seccion, linea, selector, sorted(otras)))
    return cruces


def todos_los_cruces_css(carpeta_fuentes=CARPETA_FUENTES):
    """Devuelve los cruces de CSS del src/ de verdad."""
    return buscar_cruces_css(leer_ficheros_estilos(carpeta_fuentes), leer_ficheros_javascript(carpeta_fuentes),
                             leer(os.path.join(carpeta_fuentes, NOMBRE_PLANTILLA)))


def escribir_cruces_css(cruces_css):
    """Escribe la lista de cruces de CSS: fichero, línea, selector y de quién son las piezas a las que da formato."""
    for ruta, seccion, linea, selector, otras in cruces_css:
        print(f'src/{ruta}:{linea} ({seccion})  {selector}  → piezas de {", ".join(otras)}')
    print(f'{len(cruces_css)} cruces de CSS.')


def leer_ficheros_javascript(carpeta_fuentes=CARPETA_FUENTES):
    """Devuelve {ruta desde src/: código} de todos los .js que se unen en el index.html."""
    return {os.path.relpath(ruta, carpeta_fuentes).replace(os.sep, '/'): leer(ruta)
            for ruta in ficheros_en_orden(carpeta_fuentes, CARPETA_JAVASCRIPT, '.js')}


def escribir_cruces(cruces, repetidos):
    """Escribe la lista completa de cruces, agrupada por fichero, y los nombres definidos dos veces."""
    fichero_anterior = None
    for ruta, seccion, nombre, ruta_definicion, otra in sorted(cruces):
        if ruta != fichero_anterior:
            print(f'src/{ruta} ({seccion}) usa:')
            fichero_anterior = ruta
        print(f'  {nombre}  ← src/{ruta_definicion} ({otra})')
    for nombre, rutas in sorted(repetidos.items()):
        print(f'Definido {len(rutas)} veces: {nombre} ({", ".join(rutas)})')
    print(f'{len(cruces)} cruces entre secciones; {len(repetidos)} nombres definidos más de una vez.')


def avisar_de_cruces():
    """Cuenta los cruces (de JavaScript y de CSS) y lo dice en una línea. En MODO_PARAR, además, para si hay alguno."""
    cruces, repetidos = buscar_cruces(leer_ficheros_javascript())
    cruces_css = todos_los_cruces_css()
    if not cruces and not repetidos and not cruces_css:
        return
    if MODO_CRUCES == MODO_PARAR:
        escribir_cruces(cruces, repetidos)
        escribir_cruces_css(cruces_css)
        sys.exit('Error: una sección usa algo de otra (o el núcleo de una sección). Pásalo por el contrato.')
    print(f'Aviso: {len(cruces)} cruces entre secciones, {len(repetidos)} nombres repetidos y {len(cruces_css)} cruces '
          f'de CSS (se cortan en la Etapa 7b; lista: «python3 construir.py {OPCION_CRUCES}»).')


def leer(ruta):
    """Devuelve el texto de un fichero."""
    with open(ruta, encoding='utf-8') as fichero:
        return fichero.read()


def carpetas_de(carpeta_fuentes, tipo):
    """Devuelve las carpetas donde puede haber ficheros de ese tipo ('js' o 'estilos'): src/<tipo>,
    src/nucleo/<tipo> y src/secciones/<cada sección>/<tipo>. Solo las que existen."""
    carpetas = [os.path.join(carpeta_fuentes, tipo), os.path.join(carpeta_fuentes, CARPETA_NUCLEO, tipo)]
    carpeta_secciones = os.path.join(carpeta_fuentes, CARPETA_SECCIONES)
    if os.path.isdir(carpeta_secciones):
        carpetas += [os.path.join(carpeta_secciones, seccion, tipo) for seccion in sorted(os.listdir(carpeta_secciones))]
    return [carpeta for carpeta in carpetas if os.path.isdir(carpeta)]


def ficheros_en_orden(carpeta_fuentes, tipo, extension):
    """Devuelve las rutas de los ficheros de ese tipo y extensión de todas sus carpetas, ordenados por nombre
    (01-, 02-… 99-) sin mirar en qué carpeta están; con dos nombres iguales, por la ruta."""
    rutas = [os.path.join(carpeta, nombre) for carpeta in carpetas_de(carpeta_fuentes, tipo)
             for nombre in os.listdir(carpeta) if nombre.endswith(extension)]
    return sorted(rutas, key=lambda ruta: (os.path.basename(ruta), ruta))


def comentario_de_origen(ruta, carpeta_fuentes):
    """Devuelve el comentario que se pone delante de cada fichero: /* ===== src/js/07-tareas.js ===== */"""
    ruta_relativa = os.path.relpath(ruta, os.path.dirname(carpeta_fuentes)).replace(os.sep, '/')
    return f'/* ===== {ruta_relativa} ===== */'


def unir_ficheros(carpeta_fuentes, tipo, extension):
    """Devuelve el contenido de todos los ficheros de ese tipo, cada uno precedido de su comentario de origen."""
    trozos = []
    for ruta in ficheros_en_orden(carpeta_fuentes, tipo, extension):
        texto = leer(ruta)
        # Se quita solo el salto de línea con el que acaba el fichero (las líneas en blanco se respetan)
        if texto.endswith('\n'):
            texto = texto[:-1]
        trozos.append(comentario_de_origen(ruta, carpeta_fuentes) + '\n' + texto)
    return '\n'.join(trozos)


def sustituir_marca(texto, marca, contenido):
    """Cambia la línea de la marca por el contenido. Avisa si la marca no está exactamente una vez."""
    if texto.count(marca) != 1:
        sys.exit(f'Error: la marca «{marca}» debe aparecer una vez en src/pagina.html.')
    return texto.replace(marca, contenido)


def construir_html(carpeta_fuentes=CARPETA_FUENTES):
    """Recibe la carpeta src/ (la del proyecto si no se dice) y devuelve el texto completo del index.html."""
    html = leer(os.path.join(carpeta_fuentes, NOMBRE_PLANTILLA))
    html = sustituir_marca(html, MARCA_ESTILOS, unir_ficheros(carpeta_fuentes, CARPETA_ESTILOS, '.css'))
    html = sustituir_marca(html, MARCA_JAVASCRIPT, unir_ficheros(carpeta_fuentes, CARPETA_JAVASCRIPT, '.js'))
    # «</» se escribe «<\/» (igual de válido en JSON) para que ningún texto cierre la etiqueta <script> antes de tiempo
    html = sustituir_marca(html, MARCA_EJEMPLO, leer(FICHERO_EJEMPLO).strip().replace('</', '<\\/'))
    # El aviso va justo después de <!doctype html>, que tiene que ser la primera línea
    primera_linea, resto = html.split('\n', 1)
    return f'{primera_linea}\n{AVISO_GENERADO}\n{resto}'


def comprobar_estructura_publicacion(html):
    """Recibe el texto del index.html y devuelve la lista de problemas de estructura (vacía si está bien).

    Para publicar en claude.ai se quita a mano todo lo anterior a <title>, el trozo «</head>\n<body>\n» y el
    cierre final. Eso solo funciona si cada pieza aparece exactamente una vez y en su sitio.
    """
    problemas = []
    for pieza in (ETIQUETA_TITULO, CIERRE_TITULO, PASO_CABEZA_A_CUERPO, '</head>', '<body', '</body>', '</html>'):
        veces = html.count(pieza)
        if veces != 1:
            problemas.append(f'«{pieza.encode("unicode_escape").decode()}» aparece {veces} veces (tiene que ser 1).')
    if not html.endswith(CIERRE_FINAL):
        problemas.append(f'No acaba exactamente en «{CIERRE_FINAL.encode("unicode_escape").decode()}».')
    if problemas:
        return problemas
    if not html.index(ETIQUETA_TITULO) < html.index(CIERRE_TITULO) < html.index(PASO_CABEZA_A_CUERPO):
        problemas.append('<title> tiene que ir antes de «</head>\\n<body>\\n».')
    return problemas


def parar_si_cambia_la_estructura(html):
    """Para con un aviso si el index.html ya no tiene la estructura con la que se publica en claude.ai."""
    problemas = comprobar_estructura_publicacion(html)
    if problemas:
        sys.exit('Error: cambió la estructura que se usa para publicar en claude.ai. Avisa antes de publicar.\n- '
                 + '\n- '.join(problemas))


def main():
    if OPCION_CRUCES in sys.argv[1:]:
        escribir_cruces(*buscar_cruces(leer_ficheros_javascript()))
        escribir_cruces_css(todos_los_cruces_css())
        return
    html = construir_html()
    parar_si_cambia_la_estructura(html)
    avisar_de_cruces()
    if OPCION_COMPROBAR in sys.argv[1:]:
        actual = leer(FICHERO_RESULTADO) if os.path.exists(FICHERO_RESULTADO) else ''
        if actual != html:
            sys.exit('index.html NO está al día con src/. Ejecuta «python3 construir.py» y vuelve a probar.')
        print('index.html está al día con src/.')
        return
    with open(FICHERO_RESULTADO, 'w', encoding='utf-8') as fichero:
        fichero.write(html)
    print(f'index.html generado ({html.count(chr(10)) + 1} líneas).')


if __name__ == '__main__':
    main()
