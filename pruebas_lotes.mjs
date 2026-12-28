// node pruebas_lotes.mjs
import assert from 'node:assert/strict';
import { cuentaLote } from './web/lotes.js';

const catalogo = [
  { id: 'a', precio: { medio: 3.19 } }, { id: 'b', precio: { medio: 3.38 } }, { id: 'c', precio: { medio: 50 } },
  { id: 'd', precio: { de: 7, a: 7 } }, { id: 'e' }, { id: 'f', precio: { medio: 9 } },
];
const datos = { b: { tengo: false }, c: { tengo: true } };
const r = cuentaLote({ tebeos: ['e', 'd', 'c', 'b', 'a', 'ya-no-existe'] }, catalogo, datos);
assert.equal(r.valor, 6.57); // c ya lo tenemos; d y e no tienen precio medio; f no está en el lote
assert.equal(r.faltan, 4);
assert.equal(r.sinPrecio, 2);
assert.deepEqual(r.tebeos.map(t => t.id), ['a', 'b', 'c', 'd', 'e']);
assert.deepEqual(cuentaLote({ tebeos: [] }, catalogo, datos), { tebeos: [], faltan: 0, sinPrecio: 0, valor: 0 });
console.log('lotes.js: bien');
