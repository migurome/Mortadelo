// node pruebas_nota.mjs
import assert from 'node:assert/strict';
import { ASPECTOS, nota, grado } from './web/nota.js';

const todo = (cambios = {}) => ({ ...Object.fromEntries(ASPECTOS.map(a => [a.id, 0])), ...cambios });
assert.equal(nota({}), null);
assert.equal(nota(todo()), 10);
assert.equal(grado(10), 'Nuevo');
assert.equal(nota(todo({ lomo: 1 })), 9.5);
assert.equal(nota(todo({ amarilleo: 1 })), 8.5); // manda el tope, no la resta
assert.equal(nota(todo({ faltan: 3 })), 1);
assert.equal(grado(1), 'Malo');
assert.equal(nota(Object.fromEntries(ASPECTOS.map(a => [a.id, 3]))), 0.5);
for (const a of ASPECTOS) for (let i = 1; i <= 3; i++) assert.ok(nota(todo({ [a.id]: i })) <= nota(todo({ [a.id]: i - 1 })), a.id);
console.log('nota.js: bien');
