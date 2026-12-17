/* =====================================================================
   DATOS: interfaz Store
   store.get(coleccion, id)       → documento o null
   store.set(coleccion, id, doc)  → guarda el documento (entero: lo que no venga se pierde)
   store.update(coleccion, id, cambios) → cambia solo esos campos de primer nivel; los demás no se tocan.
                                    Un campo con null (o undefined) cuenta como «no está» (ver crearParcheDeCampos)
   store.list(coleccion)          → lista de documentos
   store.remove(coleccion, id)    → true si existía
   store.onChange(funcion)        → avisa de cada cambio; devuelve cómo dejar de escuchar
   Todo devuelve promesas (async) porque el futuro adaptador de claude.db
   tarda en responder; así el resto del código no cambia al enchufarlo.
   El resto del código solo habla con `store`, nunca con localStorage.
   ===================================================================== */

/* ----- Cambiar solo unos campos (update) ----- */
// La base de claude.ai mezcla los objetos anidados clave a clave y no sabe borrar una clave. Para que «cambiar un
// campo» sea lo mismo en todos los adaptadores, el cambio se escribe como un «parche»: cada campo que cambia va
// entero y, dentro de un objeto (enlaces, valores), cada clave que ya no está va con null. Quien lee trata null
// como «no está» (ver quitarNulos).

// Recibe un valor y dice si es un objeto normal ({…}), no una lista ni null.
function esObjetoNormal(valor) {
  return valor !== null && typeof valor === 'object' && !Array.isArray(valor);
}

// Recibe el valor que había y el nuevo de un mismo campo; devuelve lo que hay que escribir para que quede el nuevo
// (si los dos son objetos, el nuevo con null en las claves que desaparecen, también por dentro).
function parcheDeValor(anterior, nuevo) {
  if (nuevo === undefined) return null;
  if (!esObjetoNormal(anterior) || !esObjetoNormal(nuevo)) return nuevo;
  const parche = {};
  for (const clave of Object.keys(anterior)) if (!(clave in nuevo)) parche[clave] = null;
  for (const [clave, valor] of Object.entries(nuevo)) parche[clave] = parcheDeValor(anterior[clave], valor);
  return parche;
}

// Recibe el documento actual (o null) y los campos que cambian; devuelve el parche para escribir.
function crearParcheDeCampos(documento, cambios) {
  const parche = {};
  for (const [campo, valor] of Object.entries(cambios)) parche[campo] = parcheDeValor((documento || {})[campo], valor);
  return parche;
}

// Recibe un documento y un parche; devuelve el documento con el parche aplicado como lo hace la base de claude.ai:
// los objetos se mezclan clave a clave y lo demás (listas incluidas) se sustituye.
function aplicarParche(documento, parche) {
  const resultado = { ...(documento || {}) };
  for (const [campo, valor] of Object.entries(parche)) {
    resultado[campo] = esObjetoNormal(valor) && esObjetoNormal(resultado[campo]) ? aplicarParche(resultado[campo], valor) : valor;
  }
  return resultado;
}

// Recibe un documento y lo devuelve sin los campos que valen null (también dentro de sus objetos): null = «no está».
function quitarNulos(documento) {
  const limpio = {};
  for (const [campo, valor] of Object.entries(documento || {})) {
    if (valor === null || valor === undefined) continue;
    limpio[campo] = esObjetoNormal(valor) ? quitarNulos(valor) : valor;
  }
  return limpio;
}

// Crea un Store a partir de un adaptador que sabe leer y escribir una colección entera.
// Recibe { leer(coleccion) → objeto {id: doc}, escribir(coleccion, objeto), escucharCambiosExternos? }.
function crearStoreBase({ leer, escribir, escucharCambiosExternos }) {
  const oyentes = new Set();

  // Avisa a todos los oyentes; si uno falla, los demás siguen recibiendo el aviso
  function avisarCambio(cambio) {
    oyentes.forEach((oyente) => {
      try { oyente(cambio); } catch (error) { console.error(error); }
    });
  }

  if (escucharCambiosExternos) escucharCambiosExternos(avisarCambio);

  // structuredClone hace una copia completa del objeto: así nadie puede
  // modificar los datos guardados por accidente al tocar lo que recibe.
  return {
    async get(coleccion, id) {
      const documento = leer(coleccion)[id];
      return documento ? structuredClone(documento) : null;
    },
    async set(coleccion, id, documento) {
      const documentos = leer(coleccion);
      documentos[id] = { ...structuredClone(documento), id };
      escribir(coleccion, documentos);
      avisarCambio({ coleccion, id, tipo: 'set' });
      return documentos[id];
    },
    async update(coleccion, id, cambios) {
      const documentos = leer(coleccion);
      const parche = crearParcheDeCampos(documentos[id], structuredClone(cambios));
      documentos[id] = { ...aplicarParche(documentos[id], parche), id };
      escribir(coleccion, documentos);
      avisarCambio({ coleccion, id, tipo: 'set' });
      return documentos[id];
    },
    async list(coleccion) {
      return Object.values(leer(coleccion)).map((documento) => structuredClone(documento));
    },
    async remove(coleccion, id) {
      const documentos = leer(coleccion);
      if (!(id in documentos)) return false;
      delete documentos[id];
      escribir(coleccion, documentos);
      avisarCambio({ coleccion, id, tipo: 'remove' });
      return true;
    },
    onChange(oyente) {
      oyentes.add(oyente);
      return () => oyentes.delete(oyente);
    }
  };
}

// Adaptador localStorage: cada colección se guarda como un objeto {id: documento}
// en la clave «panel:<coleccion>». Lanza un error si el navegador no deja guardar.
function crearStoreLocalStorage() {
  const almacen = window.localStorage;
  // En modo privado o con los datos de sitios bloqueados, escribir falla: se comprueba al principio
  const clavePrueba = PREFIJO_CLAVES + '__prueba';
  almacen.setItem(clavePrueba, '1');
  almacen.removeItem(clavePrueba);

  return crearStoreBase({
    leer(coleccion) {
      try { return JSON.parse(almacen.getItem(PREFIJO_CLAVES + coleccion)) || {}; }
      catch { return {}; }
    },
    escribir(coleccion, documentos) {
      almacen.setItem(PREFIJO_CLAVES + coleccion, JSON.stringify(documentos));
    },
    // El evento «storage» solo llega cuando cambia otra pestaña con el panel abierto
    escucharCambiosExternos(avisarCambio) {
      window.addEventListener('storage', (evento) => {
        if (evento.key && evento.key.startsWith(PREFIJO_CLAVES)) {
          avisarCambio({ coleccion: evento.key.slice(PREFIJO_CLAVES.length), id: null, tipo: 'externo' });
        }
      });
    }
  });
}

// Adaptador de respaldo en memoria: la página funciona, pero los datos se pierden al cerrarla.
function crearStoreMemoria() {
  const datos = {};
  return crearStoreBase({
    leer: (coleccion) => structuredClone(datos[coleccion] || {}),
    escribir: (coleccion, documentos) => { datos[coleccion] = structuredClone(documentos); }
  });
}

// Las tres variables las rellena elegirAlmacenDeDatos(), en 03b-store-claude.js
let store;
let datosSeGuardan = true;  // false si se usa el respaldo en memoria
let origenDatos = 'navegador';  // dónde se guardan los datos (ver ORIGEN_* en 03b-store-claude.js)

