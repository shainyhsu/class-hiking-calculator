// TrailJSON export (V130) for the load card of 路線剖面比較 (owner-only; not part of the page).
// Run: node tests/trail-json.test.js   (Node 18+, no packages). The track is synthetic: no real location is stored here.
'use strict';
const fs = require('fs'), path = require('path'), assert = require('assert');
const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
function cut(from, to) { const a = html.indexOf(from), b = html.indexOf(to, a); if (a < 0 || b < 0) throw new Error('marker not found: ' + from); return html.slice(a, b); }
const C = new Function('module', 'window', 'document', cut("var _t = (typeof window", 'if (typeof module') + '\nreturn CORE;')({}, undefined, undefined);

// a 6 km out-and-up track: 2 km flat, 2 km climbing 15 %, 2 km down 20 %, points every 10 m
const LAT0 = 24.4, LON0 = 121.3, M_LON = 1 / (Math.cos(LAT0 * Math.PI / 180) * 111320);
const pts = []; let x = 0, z = 1500;
function go(dist, grade) { for (let s = 0; s < dist; s += 10) { x += 10; z += 10 * grade; pts.push({ lat: LAT0, lon: LON0 + x * M_LON, ele: z, t: null }); } }
pts.push({ lat: LAT0, lon: LON0, ele: z, t: null }); go(2000, 0); go(2000, 0.15); go(2000, -0.20);
const tr = C.buildTrack({ name: 'synthetic', pts, wpts: [] }, { smooth: 3, cleanElevation: true });
const L = tr.total;
const secs = C.normSections(L, [
  { a: 0, b: 1000, real: null, terr: 'road', heavy: true, rain: false, run: false },
  { a: 1000, b: 1500, real: null, terr: 'road', heavy: true, rain: false, run: false, ride: true },
  { a: 1500, b: 3000, real: null, terr: 'trail', heavy: true, rain: false, run: false },
  { a: 3000, b: 4500, real: null, terr: 'root', heavy: true, rain: false, run: false },
  { a: 4500, b: L, real: null, terr: 'mud', heavy: true, rain: false, run: false }]);
const buf = { stopH: 16, walkH: 44, stopHDn: 16, walkHDn: 44, pause: 60 * 16 / 44, rest: 60 * 16 / 44, restDn: 60 * 16 / 44, transSun: 0, transRain: 0, pointSun: 0, pointRain: 0 };
const m = C.applyBuffer(C.runModelV3(tr, secs, 'sun', C.DEFAULTS), buf);
const cps = [{ d: 0, stop: 10, kind: 'start' }, { d: 2000, stop: 15, kind: 'pt' }, { d: 4000, stop: 20, kind: 'pt' }, { d: L, stop: 30, kind: 'end' }];
const rows = C.scheduleV3(cps, m, buf, 450);
let pass = 0;
function ok(cond, what) { assert.ok(cond, what); pass++; console.log('ok', what); }

const o = C.toTrailJSON(tr, secs, m, rows, null), S = o.segments, sum = (k) => S.reduce((s, q) => s + (q[k] || 0), 0);
ok(o.format === 'TrailJSON' && o.version === 1, 'format and version');
ok(Math.abs(sum('distKm') - L / 1000) < 0.002, `distances add up to the track: ${sum('distKm').toFixed(3)} vs ${(L / 1000).toFixed(3)} km`);
ok(Math.abs(sum('estMinutes') - m.total * 60) < 0.05, `moving minutes add up to the model: ${sum('estMinutes').toFixed(2)} vs ${(m.total * 60).toFixed(2)}`);
const el = rows[rows.length - 1].arr - rows[0].dep;
ok(Math.abs(sum('estMinutes') + sum('stopMinutes') - el) < 0.1, `moving + stops = start to arrival: ${(sum('estMinutes') + sum('stopMinutes')).toFixed(2)} vs ${el.toFixed(2)}`);
ok(Math.abs(o.summary.estTotalTime - el) < 0.06 && Math.abs(o.summary.movingMinutes + o.summary.stopMinutes - o.summary.estTotalTime) < 0.11, 'summary: moving + stops = total time');
const at = (km) => S.find(q => q.fromKm + q.distKm / 2 >= km);
ok(at(0.5).terrain === 'road' && at(0.5).terrainFactor === 1.0, '林道 → η 1.0');
ok(at(2.0).terrain === 'trail' && at(2.0).terrainFactor === 1.1, '一般步道 → η 1.1');
ok(at(3.5).terrain === 'root' && at(3.5).terrainFactor === 1.5, '樹根岩塊 → η 1.5');
ok(at(5.0).terrain === 'mud' && at(5.0).terrainFactor === 1.6, '泥濘草徑 → η 1.6');
ok(at(1.2).ride === true && at(1.2).estMinutes === 0, 'a ride stretch: flagged, no walking minutes');
ok(!S.some(q => 'walkMinutes' in q) && !('walkMovingMinutes' in o.summary), 'no walk: no walk fields');
ok(Math.abs(S.find(q => q.fromKm >= 2.5).gradePct - 15) < 1.5 && Math.abs(S.find(q => q.fromKm >= 4.6).gradePct + 20) < 1.5, 'grades follow the track (15 %, −20 %)');
ok(Math.abs(o.summary.totalGain - 300) < 6 && Math.abs(o.summary.totalLoss - 400) < 6, `gain and loss: ${o.summary.totalGain} / ${o.summary.totalLoss} m`);
const w = C.toTrailJSON(tr, secs, m, rows, (i) => (tr.x[i] <= 3000 ? { mv: 0.25, stop: 0.05 } : null));
const walked = w.segments.filter(q => 'walkMinutes' in q);
ok(walked.length > 0 && walked.every(q => q.fromKm < 3) && Math.abs(w.summary.walkMovingMinutes - walked.length * 0.25) < 0.06, 'a walk: its own minutes on the steps walked only');
ok(JSON.stringify(o).length < 10 * 1024 * L / 1000, `size: ${(JSON.stringify(o).length / 1024 / (L / 1000)).toFixed(1)} KB per km (under 10)`);
// V148: 柏油路面 (paved) walks with every 林道 factor (heavy, light, rain) and has η 1.0
const swap = (t) => C.normSections(L, [
  { a: 0, b: 1000, real: null, terr: t, heavy: true, rain: false, run: false },
  { a: 1000, b: 3000, real: null, terr: t, heavy: false, rain: true, run: false },
  { a: 3000, b: L, real: null, terr: t, heavy: false, rain: false, run: false }]);
const mR = C.applyBuffer(C.runModelV3(tr, swap('road'), 'sun', C.DEFAULTS), buf), mP = C.applyBuffer(C.runModelV3(tr, swap('paved'), 'sun', C.DEFAULTS), buf);
ok(mP.total > 0 && Math.abs(mR.total - mP.total) < 1e-12, `柏油路面 = 林道 time: ${(mP.total * 60).toFixed(3)} vs ${(mR.total * 60).toFixed(3)} min`);
const oP = C.toTrailJSON(tr, swap('paved'), mP, C.scheduleV3(cps, mP, buf, 450), null);
ok(oP.segments.every(q => q.terrain === 'paved' && q.terrainFactor === 1.0), '柏油路面 → η 1.0');
console.log(`${pass} passed`);
