/** Tebeos del lote y valor medio de los que no tenemos. Los que no tienen precio medio se cuentan aparte y no suman. */
export function cuentaLote(lote, catalogo, datos) {
  const tebeos = catalogo.filter(t => lote.tebeos.includes(t.id));
  const faltan = tebeos.filter(t => !datos[t.id]?.tengo);
  const conPrecio = faltan.filter(t => t.precio?.medio);
  const valor = Math.round(conPrecio.reduce((s, t) => s + t.precio.medio * 100, 0)) / 100;
  return { tebeos, faltan: faltan.length, sinPrecio: faltan.length - conPrecio.length, valor };
}
