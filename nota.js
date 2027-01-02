export const NIVELES = ['Perfecto', 'Leve', 'Notable', 'Grave'];
export const ESCALA = [[9.5, 'Nuevo'], [8.5, 'Excelente'], [7, 'Muy bueno'], [5, 'Bueno'], [3, 'Regular'], [0, 'Malo']];

// topes: nota máxima posible con ese defecto en nivel [leve, notable, grave].
// Los del amarilleo son los de CGC para papel tostado y quebradizo; los demás son criterio propio.
const G = [10, 10, 5];
export const ASPECTOS = [
  { id: 'portada', nombre: 'Portada y contraportada', ayuda: 'Brillo, color, rozaduras, esquinas gastadas', topes: G },
  { id: 'lomo', nombre: 'Lomo', ayuda: 'Grietas, arrugas, trozos que faltan, lomo torcido', topes: G },
  { id: 'encuadernacion', nombre: 'Encuadernación', ayuda: 'Hojas o cubierta sueltas, grapas oxidadas', topes: [10, 7, 4] },
  { id: 'amarilleo', nombre: 'Amarilleo del papel', ayuda: 'Leve: crema. Notable: tostado. Grave: marrón o quebradizo', topes: [8.5, 7.5, 3.5] },
  { id: 'pegamento', nombre: 'Pegamento o celo', ayuda: 'Restos de cola, celo, reparaciones caseras', topes: [8.5, 6, 4] },
  { id: 'manchas', nombre: 'Manchas y humedad', ayuda: 'Cercos, ondulado, hongos, puntos marrones', topes: G },
  { id: 'escritos', nombre: 'Escritos y sellos', ayuda: 'Nombres, bolígrafo, pasatiempos hechos, sellos, precios', topes: G },
  { id: 'roturas', nombre: 'Roturas y dobleces', ayuda: 'Desgarros, pliegues marcados, esquinas dobladas', topes: G },
  { id: 'faltan', nombre: 'Páginas que faltan', ayuda: 'Leve: un recorte. Notable: una hoja. Grave: varias o la cubierta', topes: [4, 2.5, 1] },
];
const RESTA = [0, 0.5, 1.5, 3];

/** Nota de 0,5 a 10 con los aspectos puntuados hasta ahora, o null si no hay ninguno. */
export function nota(estado = {}) {
  const vistos = ASPECTOS.filter(a => estado[a.id] != null);
  if (!vistos.length) return null;
  const suma = 10 - vistos.reduce((s, a) => s + RESTA[estado[a.id]], 0);
  const tope = Math.min(...vistos.map(a => (estado[a.id] ? a.topes[estado[a.id] - 1] : 10)));
  return Math.max(0.5, Math.min(suma, tope));
}

export const grado = n => ESCALA.find(([min]) => n >= min)[1];
