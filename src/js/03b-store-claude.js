/* =====================================================================
   DATOS EN CLAUDE.AI: Store sobre la base de datos compartida
   Cuando la página está publicada en claude.ai con la capacidad «db»,
   los datos viven en una base compartida y el móvil y el ordenador ven
   lo mismo. Fuera de claude.ai (fichero local, servidor propio) nada de
   esto se usa y sigue funcionando localStorage.

   Cómo funciona:
   - Al arrancar se suscribe a las 21 colecciones y guarda una copia local
     en memoria: get y list se responden desde ella, sin esperar a la red.
   - set, update y remove escriben documento a documento y actualizan la copia
     al momento. Si la escritura falla, deshacen su cambio y lanzan un error.
   - Las escrituras de un mismo documento van en cola: la segunda espera a que
     la base confirme la primera. Y la copia de cada documento es siempre «lo
     último que dijo la base + lo nuestro aún sin confirmar, en orden»: si una
     confirmación vieja llega tarde, no borra un cambio más nuevo (REGISTRO_INCIDENCIAS.md · I-07).
   - Los cambios hechos desde otro dispositivo llegan por la suscripción y
     se avisan a onChange con tipo «externo».
   - Hasta que la base responde, el Store que ve el resto del código es un
     «diferido»: cada llamada espera a que esté listo. Así no cambia nada
     fuera de este fichero.
   Este fichero debe ir después de 03-store.js y antes de 04-fuentes.js.
   ===================================================================== */

const ORIGEN_NAVEGADOR = 'navegador';                 // localStorage de este navegador
const ORIGEN_MEMORIA = 'memoria';                     // respaldo: se pierde al cerrar
const ORIGEN_CLAUDE_DB = 'claude-db';                 // base compartida de claude.ai
const ORIGEN_NAVEGADOR_SIN_BASE = 'navegador-sin-base'; // en claude.ai, pero sin base compartida

const ESPERA_PRIMERA_LECTURA_MS = 20000;  // Si una colección no confirma a tiempo, no se usa la base (mejor que escribir con datos a medias)
const REINTENTOS_ESCRITURA = 4;
const ESPERA_REINTENTO_MS = 400;          // Se duplica en cada intento
const CARACTER_ESCAPE_ID = '~';           // La base solo admite letras, cifras y _ - . ~ : @ +
const CARACTERES_ID_PERMITIDOS = /[A-Za-z0-9_\-.:@+]/;
const LONGITUD_MAXIMA_ID = 200;
const ESPERA_ECO_MS = 10000;              // Una escritura confirmada se sigue aplicando a la copia hasta que la base la «devuelve» (o pasa esto)

// Recibe un id cualquiera y devuelve uno que la base admite como nombre de documento.
// Los caracteres raros se escriben como «~código~» (también la propia «~»), así que
// dos ids distintos nunca dan el mismo resultado. El id original va siempre dentro del documento.
function crearIdParaBaseDeDatos(id) {
  let resultado = '';
  for (const caracter of String(id)) {
    resultado += CARACTERES_ID_PERMITIDOS.test(caracter)
      ? caracter
      : `${CARACTER_ESCAPE_ID}${caracter.codePointAt(0).toString(16)}${CARACTER_ESCAPE_ID}`;
  }
  // «.» y «..» solos no valen como nombre
  if (/^\.+$/.test(resultado)) resultado = resultado.replace(/\./g, '~2e~');
  if (resultado === '' || resultado.length > LONGITUD_MAXIMA_ID) {
    throw new Error(`El identificador «${String(id).slice(0, 40)}» no es válido para la base de datos.`);
  }
  return resultado;
}

// Devuelve el valor como texto con las claves ordenadas, para comparar documentos sin que importe el orden.
function textoCanonico(valor) {
  if (Array.isArray(valor)) return `[${valor.map(textoCanonico).join(',')}]`;
  if (valor && typeof valor === 'object') {
    const claves = Object.keys(valor).sort();
    return `{${claves.map((clave) => `${JSON.stringify(clave)}:${textoCanonico(valor[clave])}`).join(',')}}`;
  }
  return JSON.stringify(valor);
}

// Convierte el documento a JSON puro: la base no admite undefined, fechas ni funciones.
function aJSONPuro(documento) {
  return JSON.parse(JSON.stringify(documento));
}

function esperar(milisegundos) {
  return new Promise((resolver) => setTimeout(resolver, milisegundos));
}

// Convierte el error de la base en uno con una frase en español que diga qué hacer.
function crearErrorDeEscritura(error) {
  const codigo = error && error.code;
  const frases = {
    quota_exceeded: 'La base de datos compartida está llena. Borra datos que ya no uses o descarga una copia.',
    invalid_argument: 'La base de datos no ha aceptado ese dato (demasiado grande o con un formato raro).',
    resource_exhausted: 'La base de datos va saturada. Espera unos segundos y vuelve a probar.',
    revoked: 'Ya no tienes acceso a la base de datos de esta página. Recarga la página.',
    unavailable: 'No se ha podido conectar con la base de datos. Comprueba la conexión y vuelve a probar.'
  };
  const nuevo = new Error(frases[codigo] || 'No se ha podido guardar en la base de datos.');
  nuevo.code = codigo;
  nuevo.causa = error;
  return nuevo;
}

// Ejecuta una operación contra la base y la repite con espera creciente si el fallo es pasajero.
async function ejecutarConReintentos(operacion) {
  for (let intento = 0; ; intento++) {
    try {
      return await operacion();
    } catch (error) {
      const pasajero = error && (error.code === 'unavailable' || error.code === 'resource_exhausted');
      if (!pasajero || intento >= REINTENTOS_ESCRITURA) throw crearErrorDeEscritura(error);
      await esperar(ESPERA_REINTENTO_MS * 2 ** intento * (0.5 + Math.random()));
    }
  }
}

// Crea el Store sobre la base compartida. Recibe lo que devuelve claude.use("db").
// Se resuelve cuando ya están leídas todas las colecciones (o ha pasado la espera máxima).
async function crearStoreClaudeDb(db) {
  const copia = new Map(COLECCIONES.map((nombre) => [nombre, new Map()]));  // colección → (id → documento)
  const delServidor = new Map();   // «colección/id» → lo último que dijo la base (null = no existe)
  const sinConfirmar = new Map();  // «colección/id» → escrituras nuestras que la base aún no ha devuelto, en orden
  const colas = new Map();         // «colección/id» → promesa de la última escritura (la siguiente espera a esa)
  const oyentes = new Set();
  let leidoYa = false;  // Mientras se hace la primera lectura no se avisa de nada
  let nivelDeLote = 0;  // Mayor que 0 mientras corre enLote: los avisos se guardan para uno solo al final
  let huboCambiosEnLote = false;

  function avisarCambio(cambio) {
    if (nivelDeLote > 0) { huboCambiosEnLote = true; return; }
    oyentes.forEach((oyente) => {
      try { oyente(cambio); } catch (error) { console.error(error); }
    });
  }

  function documentosDe(coleccion) {
    const documentos = copia.get(coleccion);
    if (!documentos) throw new Error(`La colección «${coleccion}» no existe en el modelo de datos.`);
    return documentos;
  }

  function referencia(coleccion, id) {
    return db.collection(coleccion).doc(crearIdParaBaseDeDatos(id));
  }

  // Recibe un documento (o null) y una escritura { tipo: 'set' | 'update' | 'remove', datos }; devuelve cómo queda.
  function aplicarEscritura(documento, escritura) {
    if (escritura.tipo === 'remove') return null;
    if (escritura.tipo === 'set') return escritura.datos;
    return aplicarParche(documento, escritura.datos);
  }

  // Recalcula la copia de un documento: lo último de la base y, encima, lo nuestro sin confirmar, en orden.
  // Devuelve true si ha cambiado.
  function recalcularCopia(coleccion, id) {
    const clave = `${coleccion}/${id}`;
    const documento = (sinConfirmar.get(clave) || []).reduce(aplicarEscritura, delServidor.get(clave) ?? null);
    const documentos = documentosDe(coleccion);
    const actual = documentos.get(id) ?? null;
    if (textoCanonico(actual) === textoCanonico(documento)) return false;
    if (documento) documentos.set(id, documento); else documentos.delete(id);
    return true;
  }

  // Aplica a la copia los cambios de una instantánea. Si el documento queda igual (es una escritura nuestra
  // que vuelve), no avisa; si es distinto, lo ha cambiado otro dispositivo.
  function aplicarInstantanea(coleccion, instantanea) {
    for (const cambio of instantanea.docChanges()) {
      const datos = cambio.doc.data();
      if (!datos) continue;
      const id = String(datos.id ?? cambio.doc.id);
      const clave = `${coleccion}/${id}`;
      delServidor.set(clave, cambio.type === 'removed' ? null : aJSONPuro(datos));
      quitarLasYaDevueltas(clave);
      if (recalcularCopia(coleccion, id) && leidoYa) avisarCambio({ coleccion, id, tipo: 'externo' });
    }
  }

  // Recibe la colección, el id, la escritura para la copia y la operación contra la base. Cambia la copia al
  // momento y escribe en la base cuando haya terminado la escritura anterior del mismo documento. Si la base
  // la rechaza, la quita de la copia, avisa y lanza el error.
  function escribirEnCola(coleccion, id, escritura, operacion) {
    const clave = `${coleccion}/${id}`;
    const pendientes = sinConfirmar.get(clave) || [];
    sinConfirmar.set(clave, [...pendientes, escritura]);
    recalcularCopia(coleccion, id);
    avisarCambio({ coleccion, id, tipo: escritura.tipo === 'remove' ? 'remove' : 'set' });
    const anterior = colas.get(clave) || Promise.resolve();
    const esta = anterior.catch(() => {}).then(() => ejecutarConReintentos(operacion)).then(
      (resultado) => {
        // Confirmada, pero se sigue aplicando hasta que una instantánea la traiga: si antes llega una vieja
        // (de una escritura anterior), no la borra de la copia. Si no llega nunca, se suelta pasado un rato.
        escritura.confirmada = true;
        quitarLasYaDevueltas(clave);
        if (recalcularCopia(coleccion, id)) avisarCambio({ coleccion, id, tipo: 'externo' });
        setTimeout(() => {
          quitarDeSinConfirmar(clave, escritura);
          if (recalcularCopia(coleccion, id)) avisarCambio({ coleccion, id, tipo: 'externo' });
        }, ESPERA_ECO_MS);
        return resultado;
      },
      (error) => {
        quitarDeSinConfirmar(clave, escritura);
        if (recalcularCopia(coleccion, id)) avisarCambio({ coleccion, id, tipo: 'set' });
        throw error;
      });
    colas.set(clave, esta);
    return esta;
  }

  // Quita las escrituras ya confirmadas que la base ya ha devuelto: las que lo último de la base ya contiene
  // (aplicarlas no cambiaría nada) o las que ya se vieron devueltas antes de confirmarse. Esto último pasa si el
  // eco llega antes que la confirmación y, después, un cambio de otro dispositivo: sin la marca, la escritura se
  // seguiría aplicando encima de lo más nuevo hasta ESPERA_ECO_MS (REGISTRO_INCIDENCIAS.md · I-09).
  function quitarLasYaDevueltas(clave) {
    const servidor = delServidor.get(clave) ?? null;
    for (const escritura of sinConfirmar.get(clave) || []) {
      if (textoCanonico(aplicarEscritura(servidor, escritura)) === textoCanonico(servidor)) escritura.vista = true;
      if (escritura.confirmada && escritura.vista) quitarDeSinConfirmar(clave, escritura);
    }
  }

  function quitarDeSinConfirmar(clave, escritura) {
    const restantes = (sinConfirmar.get(clave) || []).filter((pendiente) => pendiente !== escritura);
    if (restantes.length > 0) sinConfirmar.set(clave, restantes); else sinConfirmar.delete(clave);
  }

  // Recibe la referencia del documento y el parche (con el id si la copia no tenía el documento). Escribe el parche con update; si la base lo rechaza
  // porque el documento no existe, lo pregunta a la base: si existe (llegó entre medias), repite el update; si
  // no existe, es nuevo de verdad y se crea con set. Nunca se hace set solo porque la copia local no lo tenga:
  // otro dispositivo puede estar sustituyéndolo y set pisaría el documento entero (REGISTRO_INCIDENCIAS.md · I-09).
  async function actualizarOCrear(referenciaDocumento, parche) {
    try {
      return await referenciaDocumento.update(parche);
    } catch (error) {
      // La base no tiene un código «no existe»: un update sobre un documento que falta da invalid_argument
      if (!error || error.code !== 'invalid_argument') throw error;
      const foto = await referenciaDocumento.get();
      if (foto.exists) return referenciaDocumento.update(parche);
      return referenciaDocumento.set(parche);
    }
  }

  // Se suscribe a una colección y se resuelve con la primera lectura confirmada por el servidor.
  // Si no llega a tiempo o falla, se rechaza: con datos a medias no se puede escribir sin riesgo.
  function suscribirColeccion(coleccion) {
    return new Promise((resolver, rechazar) => {
      const temporizador = setTimeout(
        () => rechazar(new Error(`La colección «${coleccion}» no ha respondido a tiempo.`)),
        ESPERA_PRIMERA_LECTURA_MS);
      db.collection(coleccion).onSnapshot((instantanea) => {
        aplicarInstantanea(coleccion, instantanea);
        if (!instantanea.metadata.fromCache) { clearTimeout(temporizador); resolver(); }
      }, (error) => {
        clearTimeout(temporizador);
        rechazar(error);
      });
    });
  }

  await Promise.all(COLECCIONES.map(suscribirColeccion));
  leidoYa = true;

  return {
    origen: ORIGEN_CLAUDE_DB,
    async get(coleccion, id) {
      const documento = documentosDe(coleccion).get(String(id));
      return documento ? structuredClone(documento) : null;
    },
    async set(coleccion, id, documento) {
      const idTexto = String(id);
      const nuevo = aJSONPuro({ ...documento, id: idTexto });
      await escribirEnCola(coleccion, idTexto, { tipo: 'set', datos: nuevo }, () => referencia(coleccion, idTexto).set(nuevo));
      return structuredClone(nuevo);
    },
    // Solo cambia esos campos: lo que otro dispositivo haya escrito en los demás se queda (ver crearParcheDeCampos)
    async update(coleccion, id, cambios) {
      const idTexto = String(id);
      const documentos = documentosDe(coleccion);
      const actual = documentos.get(idTexto);
      // Si la copia no tiene el documento, el parche lleva también el id: por si hay que crearlo
      const parche = aJSONPuro({ ...crearParcheDeCampos(actual, cambios), ...(actual ? {} : { id: idTexto }) });
      // Siempre update, aunque la copia no tenga el documento: puede que solo no haya llegado aún (ver
      // actualizarOCrear). La copia queda como «lo último de la base + este parche», igual que con un update normal.
      await escribirEnCola(coleccion, idTexto, { tipo: 'update', datos: parche },
        () => actualizarOCrear(referencia(coleccion, idTexto), parche));
      return structuredClone(documentos.get(idTexto) || null);
    },
    async list(coleccion) {
      return [...documentosDe(coleccion).values()].map((documento) => structuredClone(documento));
    },
    async remove(coleccion, id) {
      const idTexto = String(id);
      if (!documentosDe(coleccion).get(idTexto)) return false;
      await escribirEnCola(coleccion, idTexto, { tipo: 'remove' }, () => referencia(coleccion, idTexto).delete());
      return true;
    },
    // Agrupa muchos cambios seguidos (importar una copia, por ejemplo): mientras dura no avisa a nadie
    // y al terminar avisa una sola vez, para que la página no se repinte a mitad de la operación.
    async enLote(trabajo) {
      nivelDeLote++;
      try {
        return await trabajo();
      } finally {
        nivelDeLote--;
        if (nivelDeLote === 0 && huboCambiosEnLote) {
          huboCambiosEnLote = false;
          avisarCambio({ coleccion: null, id: null, tipo: 'externo' });
        }
      }
    },
    onChange(oyente) {
      oyentes.add(oyente);
      return () => oyentes.delete(oyente);
    }
  };
}

// Devuelve un Store que se puede usar ya, aunque el de verdad todavía esté conectando:
// cada llamada espera a que esté listo. Los oyentes se pasan al Store real cuando llega.
function crearStoreDiferido(promesaDelStore) {
  const oyentes = new Set();
  promesaDelStore.then((storeReal) => {
    storeReal.onChange((cambio) => {
      oyentes.forEach((oyente) => {
        try { oyente(cambio); } catch (error) { console.error(error); }
      });
    });
  });
  return {
    async get(coleccion, id) { return (await promesaDelStore).get(coleccion, id); },
    async set(coleccion, id, documento) { return (await promesaDelStore).set(coleccion, id, documento); },
    async update(coleccion, id, cambios) { return (await promesaDelStore).update(coleccion, id, cambios); },
    async list(coleccion) { return (await promesaDelStore).list(coleccion); },
    async remove(coleccion, id) { return (await promesaDelStore).remove(coleccion, id); },
    async enLote(trabajo) {
      const storeReal = await promesaDelStore;
      return typeof storeReal.enLote === 'function' ? storeReal.enLote(trabajo) : trabajo();
    },
    onChange(oyente) {
      oyentes.add(oyente);
      return () => oyentes.delete(oyente);
    }
  };
}

// Ejecuta un trabajo con muchos cambios seguidos. Si el Store sabe agruparlos (el de claude.ai), lo hace;
// si no (localStorage), simplemente lo ejecuta.
async function ejecutarEnLote(trabajo) {
  return typeof store.enLote === 'function' ? store.enLote(trabajo) : trabajo();
}

// Prepara el Store de este navegador: localStorage y, si no deja, memoria.
function crearAlmacenLocal() {
  try {
    return { store: crearStoreLocalStorage(), origen: ORIGEN_NAVEGADOR, guarda: true };
  } catch (error) {
    console.warn('localStorage no disponible; se usan datos en memoria.', error);
    return { store: crearStoreMemoria(), origen: ORIGEN_MEMORIA, guarda: false };
  }
}

// ¿Está la página dentro de claude.ai, con acceso a las capacidades?
function hayCapacidadesDeClaude() {
  return typeof window.claude === 'object' && window.claude !== null && typeof window.claude.use === 'function';
}

// Intenta conectar con la base compartida; devuelve el Store o null si no se puede.
async function conectarConClaudeDb() {
  try {
    const db = await window.claude.use('db');
    return db ? await crearStoreClaudeDb(db) : null;
  } catch (error) {
    console.error('No se ha podido conectar con la base de datos compartida.', error);
    return null;
  }
}

// Decide dónde se guardan los datos y deja listas las variables globales store, datosSeGuardan y origenDatos.
function elegirAlmacenDeDatos() {
  const local = crearAlmacenLocal();
  if (!hayCapacidadesDeClaude()) {
    store = local.store;
    datosSeGuardan = local.guarda;
    origenDatos = local.origen;
    return;
  }
  // Dentro de claude.ai: se usa la base compartida y, solo si no está, el navegador (avisando de ello)
  store = crearStoreDiferido(conectarConClaudeDb().then((remoto) => {
    if (remoto) {
      origenDatos = ORIGEN_CLAUDE_DB;
      datosSeGuardan = true;
      return remoto;
    }
    origenDatos = local.guarda ? ORIGEN_NAVEGADOR_SIN_BASE : ORIGEN_MEMORIA;
    datosSeGuardan = local.guarda;
    return local.store;
  }));
}

elegirAlmacenDeDatos();
