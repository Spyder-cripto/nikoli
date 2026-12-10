/* Cuatro de Nikoli - logica de los cuatro juegos */
(function () {
"use strict";

var $ = function (s) { return document.querySelector(s); };
var DIRS = [[1, 0], [-1, 0], [0, 1], [0, -1]];

function lsGet(k, d) { try { var v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } }
function lsSet(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }

/* ============ sonido ============ */
var AC = null, MASTER = null;
function ensureAudio() {
  if (!CFG.snd) return false;
  try {
    if (!AC) {
      var C = window.AudioContext || window.webkitAudioContext;
      if (!C) return false;
      AC = new C();
      MASTER = AC.createGain(); MASTER.gain.value = 0.45; MASTER.connect(AC.destination);
    }
    if (AC.state === 'suspended') AC.resume();
    return true;
  } catch (e) { return false; }
}
function tone(f, at, dur, type, vol, to) {
  var t0 = AC.currentTime + at;
  var o = AC.createOscillator(), g = AC.createGain();
  o.type = type || 'square'; o.frequency.setValueAtTime(f, t0);
  if (to) o.frequency.linearRampToValueAtTime(to, t0 + dur);
  g.gain.setValueAtTime(0.0001, t0);
  g.gain.exponentialRampToValueAtTime(vol || 0.08, t0 + 0.008);
  g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
  o.connect(g); g.connect(MASTER); o.start(t0); o.stop(t0 + dur + 0.02);
}
function noise(at, dur, vol) {
  var n = Math.floor(AC.sampleRate * dur), b = AC.createBuffer(1, n, AC.sampleRate), d = b.getChannelData(0);
  for (var i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / n);
  var s = AC.createBufferSource(); s.buffer = b;
  var f = AC.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 900;
  var g = AC.createGain(); g.gain.value = vol || 0.05;
  s.connect(f); f.connect(g); g.connect(MASTER); s.start(AC.currentTime + at);
}
var SEQ = {
  put:  [[700, 0, .05, 'square', .07]],
  del:  [[320, 0, .05, 'square', .055]],
  bad:  [[180, 0, .12, 'sawtooth', .06, 90]],
  hint: [[520, 0, .05, 'square', .06], [780, .05, .07, 'square', .06]],
  ball: [[600, 0, .04, 'square', .06], [900, .04, .09, 'square', .06]],
  win:  [[523, 0, .09, 'square', .08], [659, .09, .09, 'square', .08], [784, .18, .09, 'square', .08],
         [1047, .27, .22, 'square', .09]],
  rec:  [[784, 0, .07, 'square', .07], [988, .07, .07, 'square', .07], [1319, .14, .2, 'square', .08]]
};
function sfx(n) {
  if (!CFG.snd || !ensureAudio()) return;
  if (n === 'bad') noise(0, .09, .05);
  var s = SEQ[n]; if (!s) return;
  s.forEach(function (x) { tone(x[0], x[1], x[2], x[3], x[4], x[5]); });
}

/* ============ ajustes ============ */
var CFG = Object.assign({ snd: true, theme: 'dark' }, lsGet('nikoli-cfg', {}));
function saveCfg() { lsSet('nikoli-cfg', CFG); }

/* ============ paleta ============ */
var PAL = {};
var PAL_DEF = { bg: '#1b0f4a', panel: '#2a1a66', panel2: '#3d22a0', ink: '#ffffff', line: '#6a4ddb',
  sh: '#0a0426', c1: '#ff2e88', c2: '#ffdd1c', c3: '#00e07e', c4: '#22d3ff', c5: '#ff8a00',
  c6: '#b05cff', c7: '#ff5bd0', c8: '#7cff2e', off: '#2e2266', bad: '#ff3b3b', dim: '#9a8fd6', lit: '#584312' };
function readPal() {
  var cs = getComputedStyle(document.body);
  Object.keys(PAL_DEF).forEach(function (k) {
    PAL[k] = cs.getPropertyValue('--' + k).trim() || PAL_DEF[k];
  });
}
function gcol(i) { return PAL['c' + (1 + (i % 8))]; }

/* ============ estado ============ */
var META = {
  shikaku:  { nom: 'Shikaku',     col: '--c4' },
  slither:  { nom: 'Slitherlink', col: '--c1' },
  herugolf: { nom: 'Herugolf',    col: '--c3' },
  akari:    { nom: 'Akari',       col: '--c2' }
};
var LEVELS = [['medio', 'Medio'], ['dificil', 'Dificil'], ['maestro', 'Maestro']];

var APP = { game: 'shikaku', level: 'medio', idx: 0, puzzle: null, st: null, undo: [],
            t0: 0, tick: null, secs: 0, solved: false, revealed: false, sel: -1, drag: null, pz: null };

var cv = $('#cv'), ctx = cv.getContext('2d');
var GEO = { cs: 30, ox: 10, oy: 10 };

function G() { return GAMES[APP.game]; }
function push() { try { APP.undo.push(JSON.stringify(APP.st)); if (APP.undo.length > 200) APP.undo.shift(); } catch (e) {} }

/* ============ marcas ============ */
function recKey() { return 'nik-rec-' + APP.game + '-' + APP.level; }
function recs() { return lsGet(recKey(), {}); }
function saveRec(idx, secs, clean) {
  var r = recs(), k = String(idx), cur = r[k];
  if (!cur) r[k] = { t: clean ? secs : null, done: true, clean: !!clean };
  else { r[k].done = true; if (clean && (cur.t == null || secs < cur.t)) { r[k].t = secs; r[k].clean = true; } }
  lsSet(recKey(), r);
  return !cur || (clean && (!cur.t || secs < cur.t));
}

/* ============ util dibujo ============ */
function px(v) { return Math.round(v); }
function cell(c, r) { return [GEO.ox + c * GEO.cs, GEO.oy + r * GEO.cs]; }
function fillCell(r, c, col) { var p = cell(c, r); ctx.fillStyle = col; ctx.fillRect(px(p[0]), px(p[1]), GEO.cs, GEO.cs); }
function txt(s, x, y, col, size, font) {
  ctx.fillStyle = col;
  ctx.font = Math.max(7, Math.round(size)) + "px " + (font || "'Press Start 2P',monospace");
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.fillText(s, px(x), px(y) + 1);
}
var BULB = [[4, 0, 4, 1], [2, 1, 8, 1], [1, 2, 10, 6], [2, 8, 8, 1], [3, 9, 6, 1], [4, 10, 4, 1], [3, 11, 6, 3], [4, 14, 4, 2]];
function drawBulb(x, y, w, h, col) {
  var ux = w / 12, uy = h / 16; ctx.fillStyle = col;
  for (var i = 0; i < BULB.length; i++) {
    var b = BULB[i];
    ctx.fillRect(px(x + b[0] * ux), px(y + b[1] * uy), Math.ceil(b[2] * ux), Math.ceil(b[3] * uy));
  }
}
function gridBack(dots) {
  var p = APP.puzzle, cs = GEO.cs;
  ctx.fillStyle = PAL.panel2;
  ctx.fillRect(GEO.ox, GEO.oy, p.w * cs, p.h * cs);
  ctx.strokeStyle = PAL.line; ctx.lineWidth = 1;
  for (var c = 0; c <= p.w; c++) { ctx.beginPath(); ctx.moveTo(px(GEO.ox + c * cs) + .5, GEO.oy); ctx.lineTo(px(GEO.ox + c * cs) + .5, GEO.oy + p.h * cs); ctx.stroke(); }
  for (var r = 0; r <= p.h; r++) { ctx.beginPath(); ctx.moveTo(GEO.ox, px(GEO.oy + r * cs) + .5); ctx.lineTo(GEO.ox + p.w * cs, px(GEO.oy + r * cs) + .5); ctx.stroke(); }
}
function frame(col) {
  var p = APP.puzzle, cs = GEO.cs;
  ctx.strokeStyle = col; ctx.lineWidth = 3;
  ctx.strokeRect(px(GEO.ox) - 1.5, px(GEO.oy) - 1.5, p.w * cs + 3, p.h * cs + 3);
}

/* ================= SHIKAKU ================= */
var GAMES = {};
GAMES.shikaku = {
  reglas: '<h3>SHIKAKU &#183; dividir en rectangulos</h3>' +
    '<p>Parte la cuadricula en rectangulos. Cada rectangulo tiene que contener <b>un unico numero</b>, y ese numero es su <b>area</b> (cuantas casillas ocupa).</p>' +
    '<p>No puede quedar ninguna casilla fuera y los rectangulos no se solapan.</p>' +
    '<p><b>Como jugar:</b> arrastra de una esquina a otra para dibujar un rectangulo. Pulsa dentro de uno para borrarlo. Si dibujas encima de otros, los sustituye.</p>',
  init: function () { APP.st = { rects: [] }; },
  owner: function (r, c) {
    var R = APP.st.rects;
    for (var i = R.length - 1; i >= 0; i--) if (r >= R[i].r && r < R[i].r + R[i].h && c >= R[i].c && c < R[i].c + R[i].w) return i;
    return -1;
  },
  rectOk: function (R) {
    var cl = APP.puzzle.clues, n = 0, v = 0;
    for (var i = 0; i < cl.length; i++) {
      if (cl[i][0] >= R.r && cl[i][0] < R.r + R.h && cl[i][1] >= R.c && cl[i][1] < R.c + R.w) { n++; v = cl[i][2]; }
    }
    return n === 1 && v === R.h * R.w;
  },
  add: function (R) {
    var st = APP.st;
    st.rects = st.rects.filter(function (X) {
      return !(X.r < R.r + R.h && R.r < X.r + X.h && X.c < R.c + R.w && R.c < X.c + X.w);
    });
    st.rects.push(R);
  },
  down: function (x, y) {
    var p = APP.puzzle, c = Math.floor(x), r = Math.floor(y);
    if (r < 0 || c < 0 || r >= p.h || c >= p.w) return;
    APP.drag = { r0: r, c0: c, r1: r, c1: c }; draw();
  },
  move: function (x, y) {
    if (!APP.drag) return;
    var p = APP.puzzle;
    var c = Math.max(0, Math.min(p.w - 1, Math.floor(x))), r = Math.max(0, Math.min(p.h - 1, Math.floor(y)));
    if (r !== APP.drag.r1 || c !== APP.drag.c1) { APP.drag.r1 = r; APP.drag.c1 = c; draw(); }
  },
  up: function () {
    var d = APP.drag; APP.drag = null; if (!d) return;
    var R = { r: Math.min(d.r0, d.r1), c: Math.min(d.c0, d.c1), h: Math.abs(d.r0 - d.r1) + 1, w: Math.abs(d.c0 - d.c1) + 1 };
    if (R.h === 1 && R.w === 1) {
      var i = this.owner(R.r, R.c);
      if (i >= 0) { push(); APP.st.rects.splice(i, 1); sfx('del'); after(); return; }
    }
    push(); this.add(R); sfx(this.rectOk(R) ? 'put' : 'bad'); after();
  },
  solved: function () {
    var p = APP.puzzle, st = APP.st, cov = 0;
    for (var i = 0; i < st.rects.length; i++) {
      if (!this.rectOk(st.rects[i])) return false;
      cov += st.rects[i].h * st.rects[i].w;
    }
    return cov === p.w * p.h;
  },
  estado: function () {
    var p = APP.puzzle, st = APP.st, cov = 0, mal = 0;
    for (var i = 0; i < st.rects.length; i++) { cov += st.rects[i].h * st.rects[i].w; if (!this.rectOk(st.rects[i])) mal++; }
    var libres = p.w * p.h - cov;
    return (libres ? libres + ' casillas sueltas' : 'sin huecos') + (mal ? ' · ' + mal + ' mal' : '');
  },
  hint: function () {
    var sol = APP.puzzle.sol, st = APP.st;
    for (var i = 0; i < sol.length; i++) {
      var s = sol[i], yes = false;
      for (var j = 0; j < st.rects.length; j++) {
        var R = st.rects[j];
        if (R.r === s[0] && R.c === s[1] && R.h === s[2] && R.w === s[3]) { yes = true; break; }
      }
      if (!yes) { push(); this.add({ r: s[0], c: s[1], h: s[2], w: s[3] }); return true; }
    }
    return false;
  },
  reveal: function () {
    APP.st.rects = APP.puzzle.sol.map(function (s) { return { r: s[0], c: s[1], h: s[2], w: s[3] }; });
  },
  draw: function () {
    var p = APP.puzzle, st = APP.st, cs = GEO.cs, i;
    gridBack();
    for (i = 0; i < st.rects.length; i++) {
      var R = st.rects[i], ok = this.rectOk(R), col = ok ? gcol(R.r * 5 + R.c * 3) : PAL.bad;
      var q = cell(R.c, R.r);
      ctx.globalAlpha = ok ? .55 : .6; ctx.fillStyle = col;
      ctx.fillRect(px(q[0]) + 2, px(q[1]) + 2, R.w * cs - 4, R.h * cs - 4); ctx.globalAlpha = 1;
      ctx.strokeStyle = col; ctx.lineWidth = 3;
      ctx.strokeRect(px(q[0]) + 2.5, px(q[1]) + 2.5, R.w * cs - 5, R.h * cs - 5);
    }
    if (APP.drag) {
      var d = APP.drag, rr = Math.min(d.r0, d.r1), cc = Math.min(d.c0, d.c1);
      var hh = Math.abs(d.r0 - d.r1) + 1, ww = Math.abs(d.c0 - d.c1) + 1, b = cell(cc, rr);
      ctx.strokeStyle = PAL.c2; ctx.lineWidth = 3; ctx.setLineDash([6, 4]);
      ctx.strokeRect(px(b[0]) + 1.5, px(b[1]) + 1.5, ww * cs - 3, hh * cs - 3);
      ctx.setLineDash([]);
    }
    for (i = 0; i < p.clues.length; i++) {
      var cl = p.clues[i], o = cell(cl[1], cl[0]), m = Math.max(3, Math.round(cs * .13));
      ctx.fillStyle = PAL.panel;
      ctx.fillRect(px(o[0] + m), px(o[1] + m), cs - 2 * m, cs - 2 * m);
      ctx.strokeStyle = PAL.ink; ctx.lineWidth = 2;
      ctx.strokeRect(px(o[0] + m) + 1, px(o[1] + m) + 1, cs - 2 * m - 2, cs - 2 * m - 2);
      txt(String(cl[2]), o[0] + cs / 2, o[1] + cs / 2, PAL.ink, cs * (cl[2] > 9 ? .3 : .4));
    }
    frame(PAL.c4);
  }
};

/* ================= SLITHERLINK ================= */
GAMES.slither = {
  reglas: '<h3>SLITHERLINK &#183; un solo bucle</h3>' +
    '<p>Une puntos en horizontal y vertical hasta formar <b>un unico bucle cerrado</b>, que no se cruza ni se bifurca.</p>' +
    '<p>El numero de una casilla dice <b>cuantos de sus cuatro lados</b> forman parte del bucle. Las casillas sin numero pueden tener los que sea.</p>' +
    '<p><b>Como jugar:</b> pulsa entre dos puntos para poner linea; otra vez, una cruz (ahi no va); otra, lo borra. Arrastra para encadenar.</p>',
  init: function () { APP.st = { e: {} }; },
  edgeAt: function (x, y) {
    var p = APP.puzzle, best = null;
    var ry = Math.round(y), cx = Math.floor(x), dh = Math.abs(y - ry);
    if (ry >= 0 && ry <= p.h && cx >= 0 && cx < p.w) best = { k: 'h-' + ry + '-' + cx, d: dh };
    var vx = Math.round(x), cy = Math.floor(y), dv = Math.abs(x - vx);
    if (vx >= 0 && vx <= p.w && cy >= 0 && cy < p.h && (!best || dv < best.d)) best = { k: 'v-' + cy + '-' + vx, d: dv };
    if (!best || best.d > 0.42) return null;
    return best.k;
  },
  set: function (k, v) { if (v) APP.st.e[k] = v; else delete APP.st.e[k]; },
  down: function (x, y) {
    var k = this.edgeAt(x, y); if (!k) return;
    push();
    var nv = ((APP.st.e[k] || 0) + 1) % 3;
    this.set(k, nv); APP.drag = { val: nv, last: k };
    sfx(nv === 1 ? 'put' : 'del'); after();
  },
  move: function (x, y) {
    if (!APP.drag) return;
    var k = this.edgeAt(x, y); if (!k || k === APP.drag.last) return;
    APP.drag.last = k;
    if ((APP.st.e[k] || 0) !== APP.drag.val) { this.set(k, APP.drag.val); after(); }
  },
  up: function () { APP.drag = null; },
  cellCount: function (r, c) {
    var e = APP.st.e, n = 0;
    if (e['h-' + r + '-' + c] === 1) n++;
    if (e['h-' + (r + 1) + '-' + c] === 1) n++;
    if (e['v-' + r + '-' + c] === 1) n++;
    if (e['v-' + r + '-' + (c + 1)] === 1) n++;
    return n;
  },
  adj: function () {
    var e = APP.st.e, a = {}, k;
    function link(u, v) { (a[u] = a[u] || []).push(v); (a[v] = a[v] || []).push(u); }
    for (k in e) {
      if (e[k] !== 1) continue;
      var t = k.split('-'), r = +t[1], c = +t[2];
      if (t[0] === 'h') link(r + '_' + c, r + '_' + (c + 1)); else link(r + '_' + c, (r + 1) + '_' + c);
    }
    return a;
  },
  solved: function () {
    var p = APP.puzzle, a = this.adj(), ks = Object.keys(a), v;
    if (!ks.length) return false;
    for (v = 0; v < ks.length; v++) if (a[ks[v]].length !== 2) return false;
    var seen = {}, stk = [ks[0]], n = 0;
    seen[ks[0]] = 1;
    while (stk.length) {
      var x = stk.pop(); n++;
      a[x].forEach(function (y) { if (!seen[y]) { seen[y] = 1; stk.push(y); } });
    }
    if (n !== ks.length) return false;
    for (var r = 0; r < p.h; r++) for (var c = 0; c < p.w; c++) {
      var ch = p.grid[r][c];
      if (ch !== '.' && this.cellCount(r, c) !== +ch) return false;
    }
    return true;
  },
  estado: function () {
    var p = APP.puzzle, mal = 0, a = this.adj(), k;
    for (k in a) if (a[k].length > 2) mal++;
    for (var r = 0; r < p.h; r++) for (var c = 0; c < p.w; c++) {
      var ch = p.grid[r][c];
      if (ch !== '.' && this.cellCount(r, c) > +ch) mal++;
    }
    var n = 0; for (k in APP.st.e) if (APP.st.e[k] === 1) n++;
    return n + ' lineas' + (mal ? ' · ' + mal + ' puntos en conflicto' : '');
  },
  solKeys: function () {
    var s = {}, sol = APP.puzzle.sol;
    for (var i = 0; i < sol.length; i++) s[(sol[i][0] ? 'v-' : 'h-') + sol[i][1] + '-' + sol[i][2]] = 1;
    return s;
  },
  hint: function () {
    var s = this.solKeys(), e = APP.st.e, k;
    for (k in e) if (e[k] === 1 && !s[k]) { push(); this.set(k, 2); return true; }
    for (k in s) if (e[k] !== 1) { push(); this.set(k, 1); return true; }
    return false;
  },
  reveal: function () { APP.st.e = this.solKeys(); for (var k in APP.st.e) APP.st.e[k] = 1; },
  draw: function () {
    var p = APP.puzzle, cs = GEO.cs, e = APP.st.e, r, c, o;
    ctx.fillStyle = PAL.panel2;
    ctx.fillRect(GEO.ox - GEO.ox / 2, GEO.oy - GEO.oy / 2, p.w * cs + GEO.ox, p.h * cs + GEO.oy);
    var a = this.adj();
    for (r = 0; r < p.h; r++) for (c = 0; c < p.w; c++) {
      var ch = p.grid[r][c]; if (ch === '.') continue;
      o = cell(c, r);
      var n = this.cellCount(r, c), col = n > +ch ? PAL.bad : (n === +ch ? PAL.dim : PAL.ink);
      txt(ch, o[0] + cs / 2, o[1] + cs / 2, col, cs * .34);
    }
    var dot = Math.max(2, Math.round(cs * .09));
    for (r = 0; r <= p.h; r++) for (c = 0; c <= p.w; c++) {
      var d = a[r + '_' + c];
      ctx.fillStyle = d && d.length > 2 ? PAL.bad : PAL.line;
      var q = cell(c, r);
      ctx.fillRect(px(q[0] - dot / 2), px(q[1] - dot / 2), dot, dot);
    }
    var lw = Math.max(3, Math.round(cs * .13));
    ctx.lineCap = 'butt';
    for (var k in e) {
      var t = k.split('-'), kr = +t[1], kc = +t[2], q0 = cell(kc, kr);
      if (e[k] === 1) {
        ctx.fillStyle = PAL.c2;
        if (t[0] === 'h') ctx.fillRect(px(q0[0]), px(q0[1] - lw / 2), cs, lw);
        else ctx.fillRect(px(q0[0] - lw / 2), px(q0[1]), lw, cs);
      } else {
        var mx = t[0] === 'h' ? q0[0] + cs / 2 : q0[0], my = t[0] === 'h' ? q0[1] : q0[1] + cs / 2;
        var s = Math.max(2, Math.round(cs * .11));
        ctx.strokeStyle = PAL.dim; ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(px(mx - s), px(my - s)); ctx.lineTo(px(mx + s), px(my + s));
        ctx.moveTo(px(mx + s), px(my - s)); ctx.lineTo(px(mx - s), px(my + s));
        ctx.stroke();
      }
    }
  }
};

/* ================= AKARI ================= */
GAMES.akari = {
  reglas: '<h3>AKARI &#183; iluminar la sala</h3>' +
    '<p>Pon bombillas en las casillas blancas hasta que <b>todas</b> queden iluminadas. Cada bombilla ilumina su fila y su columna hasta chocar con una pared negra.</p>' +
    '<p><b>Dos bombillas no pueden verse</b> entre si. El numero de una pared dice cuantas bombillas hay pegadas a ella (arriba, abajo, izquierda y derecha).</p>' +
    '<p><b>Como jugar:</b> pulsa una casilla para poner bombilla; otra vez, un punto (aqui no va); otra, la vacia.</p>',
  init: function () { APP.st = { m: {} }; },
  segOf: function (r, c) {
    var p = APP.puzzle, out = [[r, c]];
    for (var i = 0; i < 4; i++) {
      var rr = r + DIRS[i][0], cc = c + DIRS[i][1];
      while (rr >= 0 && cc >= 0 && rr < p.h && cc < p.w && p.grid[rr][cc] === '.') { out.push([rr, cc]); rr += DIRS[i][0]; cc += DIRS[i][1]; }
    }
    return out;
  },
  lightMap: function () {
    var p = APP.puzzle, m = APP.st.m, lit = {}, k;
    for (k in m) {
      if (m[k] !== 1) continue;
      var t = k.split('_'), s = this.segOf(+t[0], +t[1]);
      for (var i = 0; i < s.length; i++) lit[s[i][0] + '_' + s[i][1]] = (lit[s[i][0] + '_' + s[i][1]] || 0) + 1;
    }
    return lit;
  },
  bad: function (lit) {
    var m = APP.st.m, out = {}, k;
    for (k in m) if (m[k] === 1 && lit[k] > 1) out[k] = 1;
    return out;
  },
  wallCount: function (r, c) {
    var p = APP.puzzle, m = APP.st.m, n = 0;
    for (var i = 0; i < 4; i++) {
      var rr = r + DIRS[i][0], cc = c + DIRS[i][1];
      if (rr >= 0 && cc >= 0 && rr < p.h && cc < p.w && m[rr + '_' + cc] === 1) n++;
    }
    return n;
  },
  down: function (x, y) {
    var p = APP.puzzle, c = Math.floor(x), r = Math.floor(y);
    if (r < 0 || c < 0 || r >= p.h || c >= p.w) return;
    if (p.grid[r][c] !== '.') return;
    push();
    var k = r + '_' + c, nv = ((APP.st.m[k] || 0) + 1) % 3;
    if (nv) APP.st.m[k] = nv; else delete APP.st.m[k];
    sfx(nv === 1 ? 'put' : 'del'); after();
  },
  move: function () {}, up: function () {},
  solved: function () {
    var p = APP.puzzle, lit = this.lightMap(), r, c;
    for (var k in APP.st.m) if (APP.st.m[k] === 1 && lit[k] > 1) return false;
    for (r = 0; r < p.h; r++) for (c = 0; c < p.w; c++) {
      var ch = p.grid[r][c];
      if (ch === '.') { if (!lit[r + '_' + c]) return false; }
      else if (ch !== '#' && this.wallCount(r, c) !== +ch) return false;
    }
    return true;
  },
  estado: function () {
    var p = APP.puzzle, lit = this.lightMap(), n = 0, r, c;
    for (r = 0; r < p.h; r++) for (c = 0; c < p.w; c++) if (p.grid[r][c] === '.' && !lit[r + '_' + c]) n++;
    var mal = Object.keys(this.bad(lit)).length;
    return (n ? n + ' a oscuras' : 'todo iluminado') + (mal ? ' · ' + mal + ' se ven entre si' : '');
  },
  hint: function () {
    var sol = APP.puzzle.sol, m = APP.st.m, i, k, s = {};
    for (i = 0; i < sol.length; i++) s[sol[i][0] + '_' + sol[i][1]] = 1;
    for (k in m) if (m[k] === 1 && !s[k]) { push(); delete APP.st.m[k]; return true; }
    for (i = 0; i < sol.length; i++) {
      k = sol[i][0] + '_' + sol[i][1];
      if (m[k] !== 1) { push(); APP.st.m[k] = 1; return true; }
    }
    return false;
  },
  reveal: function () {
    APP.st.m = {};
    APP.puzzle.sol.forEach(function (s) { APP.st.m[s[0] + '_' + s[1]] = 1; });
  },
  draw: function () {
    var p = APP.puzzle, cs = GEO.cs, lit = this.lightMap(), bad = this.bad(lit), r, c, o, k;
    gridBack();
    for (r = 0; r < p.h; r++) for (c = 0; c < p.w; c++) {
      k = r + '_' + c; o = cell(c, r);
      var ch = p.grid[r][c];
      if (ch === '.') {
        if (lit[k]) { ctx.fillStyle = PAL.lit; ctx.fillRect(px(o[0]) + 1, px(o[1]) + 1, cs - 2, cs - 2); }
        if (APP.st.m[k] === 1) drawBulb(o[0] + cs * .18, o[1] + cs * .08, cs * .64, cs * .84, bad[k] ? PAL.bad : PAL.c2);
        else if (APP.st.m[k] === 2) { ctx.fillStyle = PAL.dim; var d = Math.max(3, cs * .13); ctx.fillRect(px(o[0] + cs / 2 - d / 2), px(o[1] + cs / 2 - d / 2), px(d), px(d)); }
      } else {
        ctx.fillStyle = PAL.sh; ctx.fillRect(px(o[0]), px(o[1]), cs, cs);
        ctx.strokeStyle = PAL.line; ctx.lineWidth = 1; ctx.strokeRect(px(o[0]) + .5, px(o[1]) + .5, cs - 1, cs - 1);
        if (ch !== '#') {
          var n = this.wallCount(r, c);
          txt(ch, o[0] + cs / 2, o[1] + cs / 2, n > +ch ? PAL.bad : (n === +ch ? PAL.c3 : '#ffffff'), cs * .4);
        }
      }
    }
    frame(PAL.c2);
  }
};

/* ================= HERUGOLF ================= */
GAMES.herugolf = {
  reglas: '<h3>HERUGOLF &#183; meter cada bola</h3>' +
    '<p>Cada bola lleva un numero: la <b>distancia exacta</b> de su primer golpe, en casillas. Si no cae en un hoyo, el golpe siguiente mide <b>uno menos</b> (4, luego 3, luego 2...).</p>' +
    '<p>Se juega solo en horizontal o vertical. La bola <b>no puede caer en un bunker</b> (gris), pero si pasarle por encima. Los caminos <b>no se cruzan</b> entre si ni consigo mismos.</p>' +
    '<p>Cada bola acaba en un hoyo distinto (<b>H</b>), cayendo justo al final de un golpe. Puede volar por encima de un hoyo sin caer dentro.</p>' +
    '<p><b>Como jugar:</b> pulsa una bola y luego una de las casillas marcadas. Pulsa otra vez la bola para deshacer su ultimo golpe.</p>',
  parse: function () {
    var p = APP.puzzle, balls = [], holes = {}, bunk = {};
    for (var r = 0; r < p.h; r++) for (var c = 0; c < p.w; c++) {
      var ch = p.grid[r][c];
      if (ch === 'H') holes[r + '_' + c] = 1;
      else if (ch === '~') bunk[r + '_' + c] = 1;
      else if (ch >= '1' && ch <= '9') balls.push({ r: r, c: c, n: +ch });
    }
    var sol = [];
    for (var i = 0; i < balls.length; i++) {
      var b = balls[i], found = null;
      for (var j = 0; j < (p.sol || []).length; j++) {
        if (p.sol[j][0][0] === b.r && p.sol[j][0][1] === b.c) { found = p.sol[j]; break; }
      }
      sol.push(found);
    }
    APP.pz = { balls: balls, holes: holes, bunk: bunk, sol: sol };
  },
  init: function () {
    this.parse();
    APP.st = { paths: APP.pz.balls.map(function (b) { return [[b.r, b.c]]; }) };
    APP.sel = -1;
  },
  cellsOf: function (pts) {
    var out = [[pts[0][0], pts[0][1]]];
    for (var i = 1; i < pts.length; i++) {
      var a = pts[i - 1], b = pts[i];
      var dr = Math.sign(b[0] - a[0]), dc = Math.sign(b[1] - a[1]), r = a[0], c = a[1];
      while (r !== b[0] || c !== b[1]) { r += dr; c += dc; out.push([r, c]); }
    }
    return out;
  },
  occupied: function (skip) {
    var s = {}, self = this;
    APP.st.paths.forEach(function (pts, i) {
      if (i === skip) return;
      self.cellsOf(pts).forEach(function (q) { s[q[0] + '_' + q[1]] = i; });
    });
    return s;
  },
  finished: function (i) {
    var pts = APP.st.paths[i], last = pts[pts.length - 1];
    return pts.length > 1 && !!APP.pz.holes[last[0] + '_' + last[1]];
  },
  nextDist: function (i) { return APP.pz.balls[i].n - (APP.st.paths[i].length - 1); },
  cands: function (i) {
    if (this.finished(i)) return [];
    var p = APP.puzzle, d = this.nextDist(i);
    if (d < 1) return [];
    var own = {}, pz = APP.pz;
    this.cellsOf(APP.st.paths[i]).forEach(function (q) { own[q[0] + '_' + q[1]] = 1; });
    var other = this.occupied(i), pts = APP.st.paths[i], last = pts[pts.length - 1], out = [];
    for (var k = 0; k < 4; k++) {
      var dr = DIRS[k][0], dc = DIRS[k][1], ok = true, rr = 0, cc = 0;
      for (var s = 1; s <= d; s++) {
        rr = last[0] + dr * s; cc = last[1] + dc * s;
        if (rr < 0 || cc < 0 || rr >= p.h || cc >= p.w) { ok = false; break; }
        var key = rr + '_' + cc;
        if (own[key] || other[key] != null) { ok = false; break; }
      }
      if (!ok || pz.bunk[rr + '_' + cc]) continue;
      out.push([rr, cc]);
    }
    return out;
  },
  down: function (x, y) {
    var p = APP.puzzle, c = Math.floor(x), r = Math.floor(y), i;
    if (r < 0 || c < 0 || r >= p.h || c >= p.w) return;
    if (APP.sel >= 0) {
      var cs = this.cands(APP.sel);
      for (i = 0; i < cs.length; i++) if (cs[i][0] === r && cs[i][1] === c) {
        push(); APP.st.paths[APP.sel].push([r, c]);
        if (this.finished(APP.sel)) { sfx('ball'); APP.sel = -1; } else sfx('put');
        after(); return;
      }
    }
    var bi = -1;
    for (i = 0; i < APP.pz.balls.length; i++) if (APP.pz.balls[i].r === r && APP.pz.balls[i].c === c) bi = i;
    if (bi >= 0) {
      if (APP.sel === bi && APP.st.paths[bi].length > 1) { push(); APP.st.paths[bi].pop(); sfx('del'); }
      else APP.sel = bi;
      after(); return;
    }
    for (i = 0; i < APP.st.paths.length; i++) {
      var pts = APP.st.paths[i], last = pts[pts.length - 1];
      if (pts.length > 1 && last[0] === r && last[1] === c) { APP.sel = i; after(); return; }
    }
    APP.sel = -1; after();
  },
  move: function () {}, up: function () {},
  solved: function () {
    for (var i = 0; i < APP.st.paths.length; i++) if (!this.finished(i)) return false;
    return true;
  },
  estado: function () {
    var n = 0, stuck = 0;
    for (var i = 0; i < APP.st.paths.length; i++) {
      if (this.finished(i)) n++;
      else if (!this.cands(i).length) stuck++;
    }
    return n + ' de ' + APP.st.paths.length + ' en su hoyo' + (stuck ? ' · ' + stuck + ' sin salida' : '');
  },
  hint: function () {
    var sol = APP.pz.sol;
    for (var i = 0; i < sol.length; i++) {
      var want = sol[i], have = APP.st.paths[i];
      if (!want) continue;
      var k = 0;
      while (k < have.length && k < want.length && have[k][0] === want[k][0] && have[k][1] === want[k][1]) k++;
      if (k < want.length || have.length > want.length) {
        push();
        APP.st.paths[i] = want.slice(0, Math.min(k + 1, want.length)).map(function (q) { return [q[0], q[1]]; });
        return true;
      }
    }
    return false;
  },
  reveal: function () {
    APP.st.paths = APP.pz.sol.map(function (s, i) {
      return s ? s.map(function (q) { return [q[0], q[1]]; }) : [[APP.pz.balls[i].r, APP.pz.balls[i].c]];
    });
    APP.sel = -1;
  },
  draw: function () {
    var p = APP.puzzle, cs = GEO.cs, pz = APP.pz, self = this, r, c, o, i;
    gridBack();
    for (r = 0; r < p.h; r++) for (c = 0; c < p.w; c++) {
      if (!pz.bunk[r + '_' + c]) continue;
      o = cell(c, r);
      ctx.fillStyle = PAL.off; ctx.fillRect(px(o[0]) + 1, px(o[1]) + 1, cs - 2, cs - 2);
      ctx.strokeStyle = PAL.dim; ctx.lineWidth = 1;
      for (var t = -cs; t < cs; t += 6) {
        ctx.beginPath(); ctx.moveTo(px(o[0] + t), px(o[1] + cs)); ctx.lineTo(px(o[0] + t + cs), px(o[1])); ctx.stroke();
      }
    }
    if (APP.sel >= 0) {
      this.cands(APP.sel).forEach(function (q) {
        var o2 = cell(q[1], q[0]);
        ctx.fillStyle = PAL.c3; ctx.globalAlpha = .3; ctx.fillRect(px(o2[0]) + 1, px(o2[1]) + 1, cs - 2, cs - 2); ctx.globalAlpha = 1;
        ctx.strokeStyle = PAL.c3; ctx.lineWidth = 3; ctx.setLineDash([5, 4]);
        ctx.strokeRect(px(o2[0]) + 2.5, px(o2[1]) + 2.5, cs - 5, cs - 5); ctx.setLineDash([]);
      });
    }
    for (r = 0; r < p.h; r++) for (c = 0; c < p.w; c++) {
      if (!pz.holes[r + '_' + c]) continue;
      o = cell(c, r);
      ctx.fillStyle = PAL.sh;
      ctx.fillRect(px(o[0] + cs * .17), px(o[1] + cs * .17), px(cs * .66), px(cs * .66));
      ctx.strokeStyle = PAL.ink; ctx.lineWidth = 2;
      ctx.strokeRect(px(o[0] + cs * .17) + 1, px(o[1] + cs * .17) + 1, px(cs * .66) - 2, px(cs * .66) - 2);
      txt('H', o[0] + cs / 2, o[1] + cs / 2, PAL.ink, cs * .34);
    }
    var lw = Math.max(3, Math.round(cs * .14));
    APP.st.paths.forEach(function (pts, i) {
      if (pts.length < 2) return;
      var col = gcol(i), done = self.finished(i);
      for (var j = 1; j < pts.length; j++) {
        var a = cell(pts[j - 1][1], pts[j - 1][0]), b = cell(pts[j][1], pts[j][0]);
        var x0 = a[0] + cs / 2, y0 = a[1] + cs / 2, x1 = b[0] + cs / 2, y1 = b[1] + cs / 2;
        ctx.fillStyle = col;
        if (y0 === y1) ctx.fillRect(px(Math.min(x0, x1)), px(y0 - lw / 2), Math.abs(x1 - x0), lw);
        else ctx.fillRect(px(x0 - lw / 2), px(Math.min(y0, y1)), lw, Math.abs(y1 - y0));
        if (j < pts.length - 1) {
          var d = Math.max(4, cs * .22);
          ctx.fillRect(px(x1 - d / 2), px(y1 - d / 2), px(d), px(d));
        }
      }
      var last = pts[pts.length - 1], o4 = cell(last[1], last[0]), m2 = cs * .17;
      ctx.fillStyle = col;
      ctx.fillRect(px(o4[0] + m2), px(o4[1] + m2), px(cs - 2 * m2), px(cs - 2 * m2));
      ctx.strokeStyle = PAL.sh; ctx.lineWidth = 2;
      ctx.strokeRect(px(o4[0] + m2) + 1, px(o4[1] + m2) + 1, px(cs - 2 * m2) - 2, px(cs - 2 * m2) - 2);
      txt(done ? String(APP.pz.balls[i].n) : String(Math.max(0, self.nextDist(i))),
          o4[0] + cs / 2, o4[1] + cs / 2, PAL.sh, cs * .3);
    });
    pz.balls.forEach(function (b, i) {
      var o2 = cell(b.c, b.r), col = gcol(i), sel = APP.sel === i;
      var m = cs * .12;
      ctx.fillStyle = col;
      ctx.fillRect(px(o2[0] + m), px(o2[1] + m), px(cs - 2 * m), px(cs - 2 * m));
      ctx.strokeStyle = sel ? PAL.ink : PAL.sh; ctx.lineWidth = sel ? 3 : 2;
      ctx.strokeRect(px(o2[0] + m) + 1.5, px(o2[1] + m) + 1.5, px(cs - 2 * m) - 3, px(cs - 2 * m) - 3);
      txt(String(b.n), o2[0] + cs / 2, o2[1] + cs / 2, PAL.sh, cs * .36);
    });
    frame(PAL.c3);
  }
};

/* ============ motor ============ */
function draw() {
  if (!APP.puzzle) return;
  ctx.fillStyle = PAL.panel;
  ctx.clearRect(0, 0, cv.width, cv.height);
  G().draw();
}

function layout() {
  var p = APP.puzzle; if (!p) return;
  var box = document.querySelector('.boardwrap');
  var avail = Math.max(240, Math.min(box.clientWidth - 26, 760));
  var padc = APP.game === 'slither' ? 0.75 : 0.26;
  var cs = Math.floor(Math.min(avail / (p.w + padc * 2), 470 / (p.h + padc * 2)));
  cs = Math.max(16, Math.min(54, cs));
  GEO.cs = cs; GEO.ox = Math.round(cs * padc); GEO.oy = Math.round(cs * padc);
  var W = p.w * cs + GEO.ox * 2, H = p.h * cs + GEO.oy * 2;
  var dpr = Math.min(2, window.devicePixelRatio || 1);
  cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
  cv.style.width = W + 'px'; cv.style.height = H + 'px';
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}

function fmt(s) { return Math.floor(s / 60) + ':' + ('0' + (s % 60)).slice(-2); }
function startTimer(keep) {
  clearInterval(APP.tick);
  if (!keep) { APP.secs = 0; }
  $('#time').textContent = fmt(APP.secs);
  APP.tick = setInterval(function () {
    if (APP.solved) return;
    APP.secs++; $('#time').textContent = fmt(APP.secs);
  }, 1000);
}

function msg(s, cls) { var m = $('#msg'); m.className = cls || ''; m.innerHTML = s; }

function after() {
  draw();
  if (APP.solved) return;
  if (G().solved()) {
    APP.solved = true; clearInterval(APP.tick);
    var mejor = saveRec(APP.idx, APP.secs, !APP.revealed);
    sfx('win');
    if (mejor && !APP.revealed) setTimeout(function () { sfx('rec'); }, 700);
    msg('&#9733; RESUELTO en ' + fmt(APP.secs) + (APP.revealed ? ' (con la solucion a la vista)' : (mejor ? ' &#183; mejor marca' : '')), 'ok');
    updNav();
  } else {
    msg(G().estado());
  }
}

function load(keep) {
  var bank = (window.PUZLES[APP.game] || {})[APP.level] || [];
  if (!bank.length) { msg('No hay puzles de este nivel.', 'err'); return; }
  if (APP.idx < 0) APP.idx = bank.length - 1;
  if (APP.idx >= bank.length) APP.idx = 0;
  APP.puzzle = bank[APP.idx];
  APP.undo = []; APP.solved = false; APP.revealed = false; APP.sel = -1; APP.drag = null;
  G().init();
  layout(); draw(); startTimer(); updUI(); msg(G().estado());
}

function updNav() {
  var bank = (window.PUZLES[APP.game] || {})[APP.level] || [];
  var r = recs(), done = r[String(APP.idx)] && r[String(APP.idx)].done;
  $('#pz').innerHTML = (APP.idx + 1) + '/' + bank.length + (done ? ' <span style="color:var(--c3)">&#10003;</span>' : '');
}

function updUI() {
  var g = $('#games').children, i;
  for (i = 0; i < g.length; i++) g[i].classList.toggle('on', g[i].dataset.g === APP.game);
  var l = $('#levels').children;
  for (i = 0; i < l.length; i++) l[i].classList.toggle('on', l[i].dataset.l === APP.level);
  var col = getComputedStyle(document.body).getPropertyValue(META[APP.game].col).trim();
  $('#rules').style.setProperty('--gc', col);
  $('#rules').innerHTML = G().reglas;
  updNav();
}

/* ============ eventos ============ */
function pos(ev) {
  var r = cv.getBoundingClientRect();
  return { x: (ev.clientX - r.left - GEO.ox) / GEO.cs, y: (ev.clientY - r.top - GEO.oy) / GEO.cs };
}
cv.addEventListener('pointerdown', function (ev) {
  if (APP.solved) return;
  ev.preventDefault();
  try { cv.setPointerCapture(ev.pointerId); } catch (e) {}
  ensureAudio();
  var q = pos(ev); G().down(q.x, q.y);
});
cv.addEventListener('pointermove', function (ev) {
  if (APP.solved || !APP.drag) return;
  var q = pos(ev); G().move(q.x, q.y);
});
cv.addEventListener('pointerup', function (ev) {
  if (APP.solved) { APP.drag = null; return; }
  var q = pos(ev); G().up(q.x, q.y);
});
cv.addEventListener('pointercancel', function () { APP.drag = null; draw(); });
cv.addEventListener('contextmenu', function (e) { e.preventDefault(); });

$('#bUndo').onclick = function () {
  if (!APP.undo.length) return;
  APP.st = JSON.parse(APP.undo.pop());
  if (APP.solved) { APP.solved = false; startTimer(true); }
  APP.sel = -1; sfx('del'); draw(); msg(G().estado());
};
$('#bClear').onclick = function () {
  push(); G().init(); APP.solved = false; APP.revealed = false; startTimer();
  sfx('del'); draw(); msg(G().estado());
};
$('#bHint').onclick = function () {
  if (APP.solved) return;
  if (G().hint()) { APP.revealed = true; sfx('hint'); after(); }
  else msg('Ya no queda nada que soplar.', 'warn');
};
$('#bSolve').onclick = function () {
  G().reveal(); APP.revealed = true; APP.solved = true;
  clearInterval(APP.tick); draw();
  msg('Solucion del puzle ' + (APP.idx + 1) + '.', 'warn');
};
$('#bPrev').onclick = function () { APP.idx--; load(); };
$('#bNext').onclick = function () { APP.idx++; load(); };

$('#bSnd').onclick = function () {
  CFG.snd = !CFG.snd; saveCfg();
  $('#bSnd').innerHTML = CFG.snd ? '&#128266;' : '&#128263;';
  if (CFG.snd) { ensureAudio(); sfx('put'); }
};
$('#bTheme').onclick = function () {
  CFG.theme = CFG.theme === 'dark' ? 'light' : 'dark'; saveCfg(); applyTheme(); draw();
};
function applyTheme() {
  document.body.classList.toggle('light', CFG.theme === 'light');
  $('#bTheme').innerHTML = CFG.theme === 'light' ? '&#9728;' : '&#127769;';
  readPal();
  var g = $('#games').children;
  for (var i = 0; i < g.length; i++) {
    g[i].style.setProperty('--gc', getComputedStyle(document.body).getPropertyValue(META[g[i].dataset.g].col).trim());
  }
  if (APP.puzzle) { updUI(); draw(); }
}

window.addEventListener('resize', function () { layout(); draw(); });
document.addEventListener('keydown', function (e) {
  if (e.key === 'z' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); $('#bUndo').click(); }
  else if (e.key === 'ArrowRight' && e.altKey) $('#bNext').click();
  else if (e.key === 'ArrowLeft' && e.altKey) $('#bPrev').click();
});

/* ============ arranque ============ */
(function build() {
  var gh = $('#games');
  Object.keys(META).forEach(function (k) {
    var b = document.createElement('button');
    b.className = 'b'; b.dataset.g = k; b.textContent = META[k].nom;
    b.onclick = function () { APP.game = k; APP.idx = 0; load(); };
    gh.appendChild(b);
  });
  var lh = $('#levels');
  LEVELS.forEach(function (l) {
    var b = document.createElement('button');
    b.className = 'b sm'; b.dataset.l = l[0]; b.textContent = l[1];
    b.onclick = function () { APP.level = l[0]; APP.idx = 0; load(); };
    lh.appendChild(b);
  });
  $('#bSnd').innerHTML = CFG.snd ? '&#128266;' : '&#128263;';
  applyTheme();
  load();
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { layout(); draw(); });
})();

/* gancho para pruebas */
window.NIK = { APP: APP, GAMES: GAMES, GEO: GEO, load: load, draw: draw, after: after, G: G };

})();
