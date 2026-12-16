/* Motor de cálculo de la carta natal · Trini Navarro
   Usa Swiss Ephemeris (Astrodienst AG), la misma que usan astro.com y carta-natal.es,
   compilada para el navegador (vendor/swisseph, licencia AGPL-3.0).
   Zodiaco tropical, geocéntrico, casas Plácidus y Nodo Norte verdadero.
   Todo se calcula en el navegador de la persona: no hace falta servidor. */
import SwissEph from './vendor/swisseph/src/swisseph.js';

const SIGNOS = ['Aries', 'Tauro', 'Géminis', 'Cáncer', 'Leo', 'Virgo', 'Libra', 'Escorpio', 'Sagitario', 'Capricornio', 'Acuario', 'Piscis'];
const PLANETAS = [
  ['sol', 'Sol', 0], ['luna', 'Luna', 1], ['mercurio', 'Mercurio', 2], ['venus', 'Venus', 3], ['marte', 'Marte', 4],
  ['jupiter', 'Júpiter', 5], ['saturno', 'Saturno', 6], ['urano', 'Urano', 7], ['neptuno', 'Neptuno', 8],
  ['pluton', 'Plutón', 9], ['nodo', 'Nodo Norte', 11] // 11 = nodo verdadero
];
const FLAGS = 2 | 256; // efemérides suizas + velocidad (para saber si está retrógrado)

const rev = (x) => ((x % 360) + 360) % 360;

function enSigno(lon) {
  lon = rev(lon);
  const s = Math.floor(lon / 30), g = lon - 30 * s;
  let gr = Math.floor(g), mi = Math.floor((g - gr) * 60 + 1e-9);
  return { lon, signo: SIGNOS[s], indice: s, grados: gr, minutos: mi, texto: gr + '°' + String(mi).padStart(2, '0') + "'" };
}

function casaDe(lon, c) {
  for (let h = 1; h <= 12; h++) {
    const ini = c[h], fin = c[h % 12 + 1];
    if (rev(lon - ini) < rev(fin - ini)) return h;
  }
  return 12;
}

/* Hora local de un lugar (zona IANA, p. ej. "America/Santiago") → instante UTC.
   Usa la base de husos horarios del navegador, con los cambios históricos de horario de verano. */
function desfaseMinutos(instante, zona) {
  const f = new Intl.DateTimeFormat('en-US', { timeZone: zona, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit' });
  const p = {}; f.formatToParts(instante).forEach((x) => { p[x.type] = x.value; });
  const comoUTC = Date.UTC(+p.year, +p.month - 1, +p.day, +p.hour % 24, +p.minute, +p.second);
  return Math.round((comoUTC - instante.getTime()) / 60000);
}
function localAUTC(anio, mes, dia, hora, minuto, zona) {
  const base = Date.UTC(anio, mes - 1, dia, hora, minuto);
  let off = desfaseMinutos(new Date(base), zona);
  const off2 = desfaseMinutos(new Date(base - off * 60000), zona);
  if (off2 !== off) off = off2;
  return { utc: new Date(base - off * 60000), desfase: off };
}

let swe = null;
const listo = (async () => { swe = new SwissEph(); await swe.initSwissEph(); })();

function jdDe(fecha) {
  return swe.julday(fecha.getUTCFullYear(), fecha.getUTCMonth() + 1, fecha.getUTCDate(),
    fecha.getUTCHours() + fecha.getUTCMinutes() / 60 + fecha.getUTCSeconds() / 3600 + fecha.getUTCMilliseconds() / 3600000);
}

/* datos: { utc: Date, latitud, longitud (este +, oeste −), conHora: bool } */
async function calcularCarta(datos) {
  await listo;
  const jd = jdDe(datos.utc);
  const res = { planetas: [] };
  let cuspides = null;
  if (datos.conHora) {
    const polar = Math.abs(datos.latitud) >= 66;
    const h = swe.houses(jd, datos.latitud, datos.longitud, polar ? 'E' : 'P');
    cuspides = Array.from(h.cusps);
    res.asc = enSigno(h.ascmc[0]); res.mc = enSigno(h.ascmc[1]);
    res.sistema = polar ? 'Casas iguales (Plácidus no funciona tan al norte o al sur)' : 'Plácidus';
    res.casas = cuspides.slice(1, 13).map((x, i) => Object.assign(enSigno(x), { casa: i + 1 }));
  }
  for (const [clave, nombre, id] of PLANETAS) {
    const r = swe.calc_ut(jd, id, FLAGS);
    const p = Object.assign(enSigno(r[0]), { clave, nombre, retrogrado: clave !== 'nodo' && r[3] < 0 });
    if (cuspides) p.casa = casaDe(p.lon, cuspides);
    res.planetas.push(p);
  }
  if (!datos.conHora) { // ¿la Luna cambió de signo ese día?
    const a = swe.calc_ut(jd - 0.5, 1, FLAGS)[0], b = swe.calc_ut(jd + 0.5, 1, FLAGS)[0];
    res.lunaDudosa = Math.floor(a / 30) !== Math.floor(b / 30);
  }
  return res;
}

window.Astro = { calcularCarta, localAUTC, enSigno, SIGNOS, listo };
window.dispatchEvent(new Event('astro-listo'));
