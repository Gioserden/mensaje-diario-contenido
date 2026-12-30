#!/usr/bin/env node
// Baja de Wikipedia (español) lo de los 366 días: hechos destacados, hechos, nacimientos y feriados/santoral.
// Lo corre GitHub (la red de desarrollo no llega a Wikipedia). Contenido de Wikipedia: licencia CC BY-SA.
// Uso: node scripts/bajar-wikipedia.js <carpeta-salida> [MM ...]   (sin meses: los 12)
const fs = require('node:fs');
const path = require('node:path');

const salida = process.argv[2] || 'salida/wikipedia';
const soloMeses = process.argv.slice(3);
fs.mkdirSync(salida, { recursive: true });
const esperar = (ms) => new Promise((r) => setTimeout(r, ms));

const pagina = (p, conResumen) => ({
  titulo: p.titles?.normalized,
  descripcion: p.description,
  resumen: conResumen ? p.extract : undefined,
  url: p.content_urls?.mobile?.page,
});
const entrada = (e, conResumen) => ({
  anio: e.year,
  texto: e.text,
  paginas: (e.pages || []).slice(0, conResumen ? 3 : 2).map((p) => pagina(p, conResumen)),
});

// La API REST de la propia Wikipedia tiene límites más amplios que api.wikimedia.org.
async function bajarDia(mes, dia) {
  const url = `https://es.wikipedia.org/api/rest_v1/feed/onthisday/all/${mes}/${dia}`;
  for (let intento = 1; intento <= 6; intento++) {
    const r = await fetch(url, { headers: { 'Api-User-Agent': 'MensajeDiario/0.1 (datos de prueba)' } });
    if (r.ok) return r.json();
    // Si Wikipedia pide esperar (429), se respeta su Retry-After.
    const pide = Number(r.headers.get('retry-after')) || 0;
    const ms = Math.max(pide * 1000, 5000 * intento);
    console.log(`${mes}-${dia}: HTTP ${r.status}, intento ${intento}, espero ${ms / 1000} s`);
    await esperar(ms);
  }
  return null;
}

(async () => {
  const dias = [];
  for (let d = new Date(Date.UTC(2028, 0, 1)); d.getUTCFullYear() === 2028; d.setUTCDate(d.getUTCDate() + 1)) {
    const mes = String(d.getUTCMonth() + 1).padStart(2, '0');
    if (soloMeses.length && !soloMeses.includes(mes)) continue;
    dias.push([mes, String(d.getUTCDate()).padStart(2, '0')]);
  }
  const porMes = {};
  const fallidos = [];
  for (const [mes, dia] of dias) {
    const r = await bajarDia(mes, dia);
    if (!r) {
      fallidos.push(`${mes}-${dia}`);
      continue;
    }
    (porMes[mes] ||= []).push({
      fecha: `${mes}-${dia}`,
      destacados: (r.selected || []).map((e) => entrada(e, true)),
      hechos: (r.events || []).map((e) => entrada(e, false)),
      nacimientos: (r.births || []).map((e) => entrada(e, false)),
      feriados: (r.holidays || []).map((e) => entrada(e, false)),
    });
    await esperar(800);
  }
  for (const [mes, lista] of Object.entries(porMes)) {
    fs.writeFileSync(path.join(salida, `wikipedia-es-${mes}.json`), JSON.stringify(lista));
    const t = lista.reduce((a, d) => a + d.destacados.length + d.hechos.length, 0);
    console.log(`mes ${mes}: ${lista.length} días, ${t} hechos`);
  }
  if (fallidos.length) console.log(`No se pudieron bajar ${fallidos.length} días: ${fallidos.join(', ')}`);
  if (fallidos.length > 30) process.exit(1);
})().catch((e) => {
  console.error(e);
  process.exit(1);
});
