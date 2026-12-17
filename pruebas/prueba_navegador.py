"""Pruebas automáticas del panel en un Chrome sin ventana.

Abre index.html, lo maneja como lo haría una persona (pulsar, escribir, cambiar de página)
y comprueba el resultado. Habla con Chrome por su protocolo de depuración (CDP).

Uso (desde la carpeta del proyecto):
    python3 pruebas/prueba_navegador.py

Las pruebas se hacen sobre el index.html GENERADO. Antes de empezar se comprueba con
«construir.py --comprobar» que está al día con src/; si no, se para y avisa.

Con «--fecha AAAA-MM-DD» el navegador cree que hoy es ese día (sirve para comprobar que ninguna
prueba depende del día de la semana en que se ejecuta):
    python3 pruebas/prueba_navegador.py --fecha 2026-11-08

Necesita: Google Chrome (o Chromium) y el módulo de Python «websockets» (pip install websockets).
No toca tus datos: usa un perfil de Chrome temporal que se borra al terminar.
"""

import os
import signal
import sys

# Las pruebas de cada sección viven en src/secciones/<sección>/pruebas/: se añaden a las rutas de Python para
# poder importarlas (y ellas importan las ayudas comunes de esta carpeta).
CARPETA_PRUEBAS = os.path.dirname(os.path.abspath(__file__))
CARPETA_SECCIONES = os.path.join(os.path.dirname(CARPETA_PRUEBAS), "src", "secciones")
sys.path.insert(0, CARPETA_PRUEBAS)
for _seccion in sorted(os.listdir(CARPETA_SECCIONES)):
    if os.path.isdir(os.path.join(CARPETA_SECCIONES, _seccion, "pruebas")):
        sys.path.insert(0, os.path.join(CARPETA_SECCIONES, _seccion, "pruebas"))

# «import *» trae todas las funciones de prueba con su nombre: así ejecutar_pruebas() las llama igual que antes.
from ayudas import *
from prueba_nucleo import *
from prueba_hoy import *
from prueba_hogar import *
from prueba_proyectos import *
from prueba_estudios import *


async def probar_etapa_6a(nav):
    await probar_migracion_base_compartida(nav)
    await probar_fijo_id_determinista(nav)
    await probar_foco_sin_desplazar(nav)
    await probar_repintado_sin_salto(nav)
    await probar_borrar_nota_bandeja(nav)


OPCION_FECHA = '--fecha'


def leer_fecha_simulada():
    """Devuelve la fecha de «--fecha AAAA-MM-DD» (o None si no se ha pedido).
    Para con un error si llega cualquier otro argumento o una fecha que no existe: así una vuelta
    «con fecha» nunca se ejecuta en silencio con el día real (por ejemplo, si el shell pasa
    «--fecha 2026-11-08» como un solo argumento)."""
    argumentos = sys.argv[1:]
    if not argumentos:
        return None
    if len(argumentos) != 2 or argumentos[0] != OPCION_FECHA:
        sys.exit(f'Argumentos no válidos: {argumentos}. Uso: prueba_navegador.py [{OPCION_FECHA} AAAA-MM-DD]')
    try:
        datetime.date.fromisoformat(argumentos[1])
    except ValueError:
        sys.exit(f'Fecha no válida: «{argumentos[1]}». Usa AAAA-MM-DD con una fecha que exista.')
    return argumentos[1]


async def ejecutar_pruebas(carpeta):
    descargas = os.path.join(carpeta, 'descargas')
    os.makedirs(descargas)
    objetivos = None
    for _ in range(50):
        try:
            objetivos = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PUERTO_DEPURACION}/json'))
            break
        except OSError:
            time.sleep(0.2)
    pagina = next(objetivo for objetivo in objetivos if objetivo['type'] == 'page')
    async with websockets.connect(pagina['webSocketDebuggerUrl'], max_size=50_000_000) as conexion:
        nav = Navegador(conexion)
        await nav.enviar('Runtime.enable')
        await nav.enviar('Page.enable')
        await nav.enviar('Browser.setDownloadBehavior', behavior='allow', downloadPath=descargas)
        fecha_simulada = leer_fecha_simulada()
        if fecha_simulada:
            await nav.enviar('Page.addScriptToEvaluateOnNewDocument', source=guion_fecha_simulada(fecha_simulada))
        await nav.abrir(URL_PANEL)
        # Se imprime el día que ve el panel (no el pedido) y, si se simula, se comprueba que llega de verdad
        hoy_panel = await nav.evaluar('obtenerHoy()')
        dia_semana = await nav.evaluar('DIAS_SEMANA[diaDeLaSemana(obtenerHoy())]')
        print(f'Día de las pruebas en el panel: {hoy_panel} ({dia_semana}){" · simulado" if fecha_simulada else " · real"}')
        if fecha_simulada:
            comprobar('La fecha simulada llega al panel', hoy_panel == fecha_simulada, f'{hoy_panel} ≠ {fecha_simulada}')

        await probar_arranque_y_ejemplo(nav, carpeta)
        await probar_navegacion(nav)
        await probar_copia_de_seguridad(nav, descargas)
        await probar_enlaces(nav)
        await probar_textos_de_etapas(nav)
        await probar_registro_secciones(nav)
        await probar_contrato_secciones(nav)
        await probar_contrato_elementos(nav)
        await probar_contrato_enganches(nav)
        await probar_reglas_de_fechas(nav)
        await probar_orden_de_la_lista(nav)
        await probar_validacion(nav)
        await probar_hecha_y_deshacer(nav)
        await probar_formulario(nav, carpeta)
        await probar_semanas_del_mes(nav)
        await probar_calendario_y_filtros(nav)
        await probar_logica_hoy(nav)
        await probar_bloques_hoy(nav, carpeta)
        await probar_logica_tablero_semana(nav)
        await probar_tablero_semanal(nav)
        await probar_logica_hogar(nav)
        await probar_pagina_hogar(nav, carpeta)
        await probar_hogar_movil(nav, carpeta)
        await probar_formato_importes(nav)
        await probar_meses_balance(nav)
        await probar_reglas_balance(nav)
        await probar_plantillas(nav)
        await probar_pagina_balance(nav, carpeta)
        await probar_subpestanas_hogar(nav)
        await probar_subpestanas_proyectos(nav)
        await probar_subpestanas_estudios(nav)
        await probar_avisos_de_subpestanas_nucleo(nav)
        await probar_subpestana_activa_entera_movil(nav)
        await probar_avisos_de_subpestanas_hoy(nav)
        await probar_avisos_de_subpestanas_estudios(nav)
        await probar_avisos_de_subpestanas_proyectos(nav)
        await probar_avisos_de_subpestanas_hogar(nav)
        await probar_tablero_proyectos(nav)
        await probar_logica_proyectos(nav)
        await probar_markdown_proyectos(nav)
        await probar_vista_proyecto(nav)
        await probar_pasos_en_hoy(nav)
        await probar_proyectos_movil(nav, carpeta)
        await probar_terminar_proyecto(nav)
        await probar_marcar_paso_sin_pisar(nav)
        await probar_pasos_desde_tablero(nav)
        await probar_diario_desde_tablero(nav)
        await probar_deshacer_comun(nav)
        await probar_linea_diario_pagina(nav)
        await probar_borrar_evento_al_completar(nav)
        await probar_editar_paso_con_fecha(nav)
        await probar_pestana_cajon(nav, carpeta)
        await probar_logica_seguimiento(nav)
        await probar_pagina_seguimiento(nav, carpeta)
        await probar_botones_revision_estrecha(nav)
        await probar_logica_estudios(nav)
        await probar_pagina_estudios(nav, carpeta)
        await probar_lectores_fuentes(nav)
        probar_estructura_publicacion()
        probar_cruces_entre_secciones()
        probar_cruces_css()
        probar_construir_lee_carpetas()
        probar_secciones_separadas()
        ultima_lectura_excel = await probar_sincronizacion(nav, carpeta)
        await probar_orden_estudios(nav)
        await probar_linea_estado(nav, carpeta)
        await probar_alias(nav, ultima_lectura_excel)
        await probar_completar_por_fecha(nav, ultima_lectura_excel)
        await probar_canvas_pasadas_hechas(nav, ultima_lectura_excel)
        await probar_gestion_asignaturas(nav, ultima_lectura_excel)
        await probar_etiqueta_fuente(nav, ultima_lectura_excel)
        await probar_cambio_de_pagina(nav)
        await probar_borrar_y_descartar(nav, ultima_lectura_excel)
        await probar_sincronizar_practicas(nav, ultima_lectura_excel)
        await probar_practicas_agenda(nav, ultima_lectura_excel)
        await probar_practicas_interfaz(nav, ultima_lectura_excel, carpeta)
        await probar_practicas_por_apuntar(nav, ultima_lectura_excel)
        await probar_agenda_sin_duplicar_practicas(nav, ultima_lectura_excel)
        await probar_crear_asignatura_de_fuente(nav, ultima_lectura_excel)
        await probar_practica_vuelve_a_pendiente(nav, ultima_lectura_excel)
        await probar_tarjetas_plegables(nav, ultima_lectura_excel)
        await probar_mas_tarjetas_plegables(nav, ultima_lectura_excel)
        await probar_desplegables_dentro(nav)
        await probar_pintado_sin_pisar(nav)
        await probar_pagina_ajustes(nav, carpeta)
        await probar_reglas_tipo(nav)
        await probar_efecto_ajustes(nav)
        await probar_copia_ajustes(nav)
        await probar_ajustes_campo_a_campo(nav)
        await probar_ajustes_en_claude_con_retrasos(nav)
        await probar_importar_con_otro_dispositivo_guardando(nav)
        await probar_copia_estudios(nav)
        await probar_resumen_sin_repetidas(nav)
        await probar_notas_sin_doble_conversion(nav)
        await probar_etapa_6a(nav)
        await probar_etapa_6b(nav, fecha_simulada=fecha_simulada)
        await probar_excel_guardado(nav)
        await probar_excel_guardado_con_conector(nav, fecha_simulada=fecha_simulada)
        await probar_canvas_google(nav, fecha_simulada=fecha_simulada)
        await probar_canvas_no_lee_el_panel(nav, fecha_simulada=fecha_simulada)
        await probar_limpiar_fantasmas_canvas(nav, fecha_simulada=fecha_simulada)
        await probar_union_canvas(nav, fecha_simulada=fecha_simulada)
        await probar_calendario_sin_lo_de_canvas(nav, fecha_simulada=fecha_simulada)
        await probar_mover_alias(nav, fecha_simulada=fecha_simulada)
        await probar_canvas_sin_asignatura(nav, fecha_simulada=fecha_simulada)
        await probar_sincronizar_ahora_con_canvas(nav, fecha_simulada=fecha_simulada)
        await probar_aviso_resultado_sincronizar(nav, fecha_simulada=fecha_simulada)
        await probar_estado_fuentes_canvas(nav, fecha_simulada=fecha_simulada)
        await probar_hace_cuanto_fuentes(nav, fecha_simulada=fecha_simulada)
        await probar_quitar_todas_descartadas(nav, fecha_simulada=fecha_simulada)
        await probar_aviso_semana_sin_gastos(nav, fecha_simulada=fecha_simulada)
        await probar_ajuste_calendario_canvas(nav)
        await probar_barra_sincronizacion(nav, fecha_simulada=fecha_simulada)
        await probar_botones_de_lectura_al_repintar(nav, fecha_simulada=fecha_simulada)
        await probar_lector_carpetas(nav, fecha_simulada=fecha_simulada)
        await probar_novedades_carpetas(nav)
        await probar_pendientes_carpetas(nav)
        await probar_carpetas_pasada_recientes(nav)
        await probar_carpetas_after_date_time_medianoche(nav)
        await probar_carpetas_falta_dos_revisiones(nav)
        await probar_carpetas_eliminado_con_listado(nav)
        await probar_carpetas_indice_que_pierde_al_azar(nav)
        await probar_carpetas_comprobacion_visible(nav)
        await probar_carpetas_listado_entero(nav)
        await probar_fecha_con_anio(nav)
        await probar_recuento_en_azul(nav)
        await probar_cabecera_novedades_movil(nav)
        await probar_interfaz_carpetas(nav, fecha_simulada=fecha_simulada)
        await probar_pendientes_carpetas_interfaz(nav, fecha_simulada=fecha_simulada)
        await probar_pendientes_carpetas_tras_v24(nav, fecha_simulada=fecha_simulada)
        await probar_carpetas_dos_tarjetas(nav, fecha_simulada=fecha_simulada)
        await probar_carpetas_categorias_y_grupos(nav, fecha_simulada=fecha_simulada)
        await probar_carpetas_fila_y_detalle(nav, fecha_simulada=fecha_simulada)
        await probar_carpetas_buscador(nav, fecha_simulada=fecha_simulada)
        await probar_carpetas_parejas(nav, fecha_simulada=fecha_simulada)
        await probar_carpetas_desplegables_dentro(nav, fecha_simulada=fecha_simulada)
        await probar_detalle_entregas_cuadra(nav, fecha_simulada=fecha_simulada)
        await probar_detalle_cumplir_cuadra(nav, fecha_simulada=fecha_simulada)
        await probar_reglas_i18(nav, fecha_simulada=fecha_simulada)
        await probar_por_confirmar_estudios(nav)
        await probar_hechas_tarjeta_propia(nav)
        await probar_por_confirmar_hoy(nav)
        await probar_para_hoy(nav)
        await probar_subpestanas_hoy(nav)
        await probar_detalle_barras_raton_y_toque(nav, fecha_simulada=fecha_simulada)
        await probar_detalle_barras_teclado(nav, fecha_simulada=fecha_simulada)
        await probar_detalle_barras_tamanos(nav, fecha_simulada=fecha_simulada)
        await probar_detalle_barras_sin_solo_color(nav, fecha_simulada=fecha_simulada)
        await probar_calendario_logica(nav)
        await probar_calendario_panel_conector(nav, fecha_simulada=fecha_simulada)
        await probar_calendario_interfaz(nav, fecha_simulada=fecha_simulada)
        await probar_lector_practicas(nav, fecha_simulada=fecha_simulada)
        await probar_mejoras_interfaz(nav, carpeta)
        await probar_movil(nav, carpeta)
        await probar_aviso_no_tapa_el_final(nav)
        await probar_barra_sincronizacion_no_tapa_el_final(nav)
        await probar_tarjetas_hoy_ancho_movil(nav)
        await probar_escape_cajon_escritorio(nav)
        await probar_copia_etapa4(nav)
        await probar_copia_antigua(nav)
        await probar_abierto_desde_disco(nav)
        comprobar('Sin errores de JavaScript', not nav.errores_js, str(nav.errores_js))


def comprobar_index_al_dia():
    """Para las pruebas si index.html no se ha regenerado después de cambiar src/."""
    resultado = subprocess.run([sys.executable, os.path.join(RAIZ_PROYECTO, 'construir.py'), '--comprobar'])
    if resultado.returncode != 0:
        sys.exit('Pruebas canceladas: regenera index.html con «python3 construir.py».')


def cerrar_grupo_de_procesos(proceso):
    """Cierra el proceso y todos sus hijos (Chrome lanza varios que, si no, siguen vivos y ocupan el puerto).
    Cada uno se lanza con start_new_session=True: su grupo de procesos es solo suyo."""
    try:
        os.killpg(proceso.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass  # Ya había terminado
    proceso.wait()


def salir_al_recibir_sigterm(_senal, _marco):
    """Convierte SIGTERM en una salida normal para que el «finally» de main cierre Chrome y el servidor."""
    sys.exit(1)


def main():
    comprobar_index_al_dia()
    signal.signal(signal.SIGTERM, salir_al_recibir_sigterm)
    carpeta = tempfile.mkdtemp(prefix='prueba-panel-')
    servidor = subprocess.Popen([sys.executable, '-m', 'http.server', str(PUERTO_SERVIDOR), '-d', RAIZ_PROYECTO],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    chrome = subprocess.Popen([buscar_chrome(), '--headless=new', f'--remote-debugging-port={PUERTO_DEPURACION}',
                               '--no-first-run', f'--user-data-dir={os.path.join(carpeta, "perfil")}',
                               f'--window-size={ANCHO_ESCRITORIO},{ALTO_ESCRITORIO}', 'about:blank'],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    try:
        asyncio.run(ejecutar_pruebas(carpeta))
    finally:
        cerrar_grupo_de_procesos(chrome)
        cerrar_grupo_de_procesos(servidor)
    fallos = [nombre for nombre, correcto in resultados if not correcto]
    print(f'\n{len(resultados) - len(fallos)} de {len(resultados)} comprobaciones correctas')
    print(f'Capturas en: {carpeta}')
    sys.exit(1 if fallos else 0)


if __name__ == '__main__':
    main()
