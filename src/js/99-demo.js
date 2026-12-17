/* =====================================================================
   DEMOSTRACIÓN (index.html?demo)
   Con ?demo en la dirección y sin datos guardados en este navegador, se
   carga solo el ejemplo: así quien abre la demo no ve el panel vacío.
   Si ya hay datos, no se toca nada.
   ===================================================================== */
if (new URLSearchParams(location.search).has('demo')) {
  hayDatosGuardados().then((hayDatos) => {
    if (!hayDatos) return cargarEjemplo();
  });
}
