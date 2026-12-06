// Draws the Halaib Triangle as part of Sudan: moves the area between the 22nd parallel and the
// 1902 administrative line from Egypt's polygon to Sudan's, then rebuilds the shared-arc topology.
const fs = require('fs'), tc = require('topojson-client'), tsv = require('topojson-server');
const [,, inp, out] = process.argv;
const w = JSON.parse(fs.readFileSync(inp));
const fc = tc.feature(w, w.objects.countries);
const near = (a, b) => Math.abs(a[0] - b[0]) < 0.02 && Math.abs(a[1] - b[1]) < 0.02;
// 1902 administrative line, from where it meets the Red Sea coast down to the 22nd parallel (approximate, lon/lat)
const ADMIN = [[35.70, 22.94], [35.38, 22.86], [35.15, 22.70], [34.86, 22.60], [34.62, 22.42], [34.38, 22.30], [34.20, 22.13], [34.08, 22.0]];
const COAST_S = [36.87, 22.0];
const ring = id => { const g = fc.features.find(f => f.id === id).geometry; if (g.type !== 'Polygon') throw id + ' not a polygon'; return g.coordinates[0]; };
// Egypt: drop the coast south of (35.70,22.94) and the 22N segment east of 34.08E; close along the admin line instead
{
  const r0 = ring('EGY'); const r = r0.slice(0, -1);                     // open ring
  const i = r.findIndex(p => near(p, ADMIN[0])); if (i < 0) throw 'EGY anchor not found';
  const n = r.length; const seq = [];
  // walk forward from the admin anchor's successor and keep only vertices outside the triangle
  for (let k = 1; k < n; k++) { const p = r[(i + k) % n];
    const inTri = (Math.abs(p[1] - 22) < 0.01 && p[0] > ADMIN.at(-1)[0] - 1e-6) || near(p, [36.23, 22.63]);
    if (!inTri) seq.push(p); }
  // seq runs from the first vertex after the triangle to the vertex before the anchor; prepend the admin line reversed? ring order:
  // ... -> (35.70,22.94) -> [triangle removed] -> (24.98,22) ...  so insert the admin line right after the anchor
  const nr = [ADMIN[0], ...ADMIN.slice(1), ...seq]; nr.push(nr[0]);
  fc.features.find(f => f.id === 'EGY').geometry.coordinates[0] = nr;
}
// Sudan: at (36.87,22) go up the coast to (35.70,22.94), down the admin line to (34.08,22), then continue west along 22N
{
  const r = ring('SDN'); const k = r.findIndex(p => near(p, COAST_S)); if (k < 0) throw 'SDN anchor not found';
  const prev = r[(k - 1 + r.length) % r.length], next = r[(k + 1) % r.length];
  const westIsNext = Math.abs(next[1] - 22) < 0.02 && next[0] < COAST_S[0];
  const tri = [[36.23, 22.63], ...ADMIN];                                 // coast north, then the admin line south-west
  const nr = westIsNext ? [...r.slice(0, k + 1), ...tri, ...r.slice(k + 1)] : [...r.slice(0, k), ...[...tri].reverse(), ...r.slice(k)];
  nr[nr.length - 1] = nr[0];
  fc.features.find(f => f.id === 'SDN').geometry.coordinates[0] = nr;
}
const t = tsv.topology({ countries: fc }, 1e5);
for (const g of t.objects.countries.geometries) g.properties = {};
fs.writeFileSync(out, JSON.stringify(t));
const area = id => require('d3-geo').geoArea(fc.features.find(f => f.id === id)) * 6371 ** 2;
console.log('written', fs.statSync(out).size, 'bytes; SDN km2', Math.round(area('SDN')), 'EGY km2', Math.round(area('EGY')));
