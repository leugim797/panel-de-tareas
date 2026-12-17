/* =====================================================================
   DESCARGAS EN CLAUDE.AI
   Dentro de claude.ai el navegador bloquea las descargas que inicia la
   propia página (el truco del enlace con «download»). La capacidad
   «downloads» sí las permite: enseña al usuario el nombre y el tamaño y
   solo guarda el fichero si acepta. Fuera de claude.ai no se usa y
   descargarFichero sigue funcionando como siempre.
   Este fichero debe ir después de 03b-store-claude.js (usa hayCapacidadesDeClaude).
   ===================================================================== */

// Recibe el nombre y el contenido (texto) de un fichero y abre la confirmación de «downloads». Devuelve
// { respuesta }, una promesa que se cumple con true si lo guardó o false si dijo que no o falló (ya avisado); va
// envuelta en un objeto para que quien llama pueda decidir cuánto esperarla (la copia espera como mucho 3 minutos,
// 38-barra-sincronizacion.js). Devuelve null si no hay «downloads»: entonces quien llama usa el método de siempre.
async function pedirConfirmacionDeDescarga(nombre, contenido) {
  if (!hayCapacidadesDeClaude()) return null;
  let descargas;
  try {
    descargas = await window.claude.use('downloads');
  } catch (error) {
    console.error('No se ha podido cargar la capacidad de descargas.', error);
    return null;
  }
  if (!descargas) return null;
  return { respuesta: leerRespuestaDeDescarga(descargas.save({ filename: nombre, data: contenido })) };
}

// Recibe la promesa de save() y devuelve true si se guardó o false si no (nunca lanza un error). Un «declined» (dijo
// que no, o dejó caducar la confirmación) no es un fallo; cualquier otro error sí, y se avisa.
async function leerRespuestaDeDescarga(guardado) {
  try {
    await guardado;
    return true;
  } catch (error) {
    if (error && error.code === 'declined') return false;
    console.error('No se ha podido guardar el fichero.', error);
    const frase = error && error.code === 'rate_limited'
      ? 'Hay otra descarga esperando tu respuesta. Contéstala y vuelve a probar.'
      : 'No se ha podido guardar el fichero.';
    mostrarNotificacion(frase);
    return false;
  }
}
