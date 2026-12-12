/* PRIME landing: page-local choreography and the signature move.
   The engine (scrollcraft.js) drives cues, wipes and counters from the act's progress.
   This file reads the same progress and drives what the kit does not cover:
   the divider, the layered hologram planes, and the week dial, whose every number
   comes from PRIME's own engine (prime-engine.js). */
(function () {
  'use strict';
  var E = window.PrimeEngine;
  var act = document.querySelector('[data-sc-act]');
  var stage = document.getElementById('split');
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var finePointer = window.matchMedia('(hover: hover) and (pointer: fine)').matches;

  ScrollCraft.mount(document.body);

  /* ---------------------------------------------------------------- helpers */
  var clamp = function (v, a, b) { return Math.min(b, Math.max(a, v)); };
  var seg = function (p, a, b) { return clamp((p - a) / (b - a), 0, 1); };
  var ease = function (t) { return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; };
  var nf0 = new Intl.NumberFormat('he-IL', { maximumFractionDigits: 0 });
  var nf1 = new Intl.NumberFormat('he-IL', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  var nf2 = new Intl.NumberFormat('he-IL', { maximumFractionDigits: 2 });
  var fmtDate = function (d) { return d.toLocaleDateString('he-IL', { day: 'numeric', month: 'long', year: 'numeric' }); };
  var one = function (n) { return Math.round(n * 10) / 10; };
  var K = {};
  Array.prototype.forEach.call(document.querySelectorAll('[data-k]'), function (el) { (K[el.getAttribute('data-k')] = K[el.getAttribute('data-k')] || []).push(el); });
  var put = function (k, v) { (K[k] || []).forEach(function (el) { if (el.textContent !== v) el.textContent = v; }); };

  /* ---------------------------------------------------------------- the model (PRIME's engine) */
  var input = { sex: 'female', age: 34, heightCm: 165, weightKg: 78, targetKg: 68, activity: 'moderate', strength: true, mine: false };
  var M = null;

  function compute(inp) {
    var bf = E.estimateBodyFatFromBmi(inp.sex, inp.age, E.bmi(inp.weightKg, inp.heightCm));
    var profile = {
      name: '', sex: inp.sex, age: inp.age, heightCm: inp.heightCm, weightKg: inp.weightKg,
      bodyFatPct: bf, bodyFatSource: 'estimate', activity: inp.activity,
      trainingDaysPerWeek: inp.strength ? 3 : 0, strengthTraining: inp.strength, sleepHours: 7,
      goal: inp.targetKg < inp.weightKg ? 'fat_loss' : 'muscle_gain', pace: 'balanced',
      targetWeightKg: inp.targetKg, diet: 'omnivore', kosher: false, allergies: [], dislikes: [],
      mealsPerDay: 4, maxPrepMinutes: 30, screening: E.EMPTY_SCREENING
    };
    var t = E.computeTargets(profile);
    var plan = t.goalPlan;
    // exactly the call the app's body-journey screen makes (src/ui/BodyJourney.tsx)
    var path = E.simulateJourney({
      sex: profile.sex, age: profile.age, heightCm: profile.heightCm, weightKg: profile.weightKg,
      bodyFatPct: bf, tdee: t.tdee.value, strengthTraining: profile.strengthTraining,
      weeklyKg: t.weeklyChangeKg.value, targetKg: plan ? plan.targetKg : undefined, maxWeeks: plan ? 104 : 26
    });
    var last = path.length - 1;
    var goalWeeks = plan && plan.weeks ? plan.weeks : last;
    var body = function (pt) { return { sex: profile.sex, heightCm: profile.heightCm, weightKg: pt.weightKg, bodyFatPct: pt.bodyFatPct }; };
    var today = body(path[0]);
    var end = body(path[last]);
    var EMPH = 2.2; // the app's own emphasis for the illustration; the numbers are not exaggerated
    var widths = path.map(function (pt) { return E.figureWidths(body(pt), today, EMPH, end); });
    return {
      inp: inp, profile: profile, bf: bf, t: t, plan: plan, path: path, last: last, goalWeeks: goalWeeks,
      todayW: E.figureWidths(today), widths: widths, start: new Date()
    };
  }

  function calWeek(i) { return M.last ? Math.round((i * M.goalWeeks) / M.last) : 0; }

  /* ---------------------------------------------------------------- figures */
  var figs = {
    today: document.querySelector('.scene--today .fig'),
    goal: document.querySelector('.scene--goal .fig')
  };
  function drawFig(svg, w, sel) {
    var p = E.bodyPaths(w, M.profile.sex);
    var q = function (k) { return svg.querySelector('[' + sel + '="' + k + '"]'); };
    q('body').setAttribute('d', p.body);
    q('arm0').setAttribute('d', p.arms[0]);
    q('arm1').setAttribute('d', p.arms[1]);
  }
  function widthsAt(x) {
    var i = Math.floor(x), f = x - i;
    if (i >= M.last) return M.widths[M.last];
    return E.lerpWidths(M.widths[i], M.widths[i + 1], f);
  }

  /* ---------------------------------------------------------------- static scenery */
  function floorGrid(g) {
    var ns = 'http://www.w3.org/2000/svg', out = '';
    for (var k = 1; k <= 9; k++) { var y = 260 - 260 * Math.pow(k / 9, 2.1); out += '<line x1="0" x2="1800" y1="' + y.toFixed(1) + '" y2="' + y.toFixed(1) + '"/>'; }
    for (var j = -28; j <= 28; j++) { out += '<line x1="900" y1="-40" x2="' + (900 + j * 70) + '" y2="260"/>'; }
    g.innerHTML = out; void ns;
  }
  // motes stay around the body, never under the copy: a bright dot under a line of type is a contrast failure
  function motes(g, seed, side) {
    var r = seed, rnd = function () { r = (r * 9301 + 49297) % 233280; return r / 233280; }, out = '';
    var x0 = side === 'today' ? 30 : 270;
    for (var i = 0; i < 22; i++) {
      out += '<circle cx="' + (x0 + rnd() * 300).toFixed(1) + '" cy="' + (90 + rnd() * 220).toFixed(1) + '" r="' + (0.7 + rnd() * 1.5).toFixed(2) + '" opacity="' + (0.16 + rnd() * 0.4).toFixed(2) + '"/>';
    }
    g.innerHTML = out;
  }
  Array.prototype.forEach.call(document.querySelectorAll('.floorgrid'), floorGrid);
  Array.prototype.forEach.call(document.querySelectorAll('.motes'), function (g, i) { motes(g, 17 + i * 101, i === 0 ? 'today' : 'goal'); });

  var tickG = document.querySelector('.dial__ticks g');
  var ticks = [];
  function drawTicks() {
    var n = Math.min(M.goalWeeks, 52), out = '';
    for (var i = 0; i <= n; i++) { var y = (300 * i / Math.max(n, 1)).toFixed(1); out += '<line x1="' + (i % 4 === 0 ? 2 : 7) + '" x2="' + (i % 4 === 0 ? 22 : 17) + '" y1="' + y + '" y2="' + y + '"/>'; }
    tickG.innerHTML = out;
    ticks = Array.prototype.slice.call(tickG.children);
  }

  /* ---------------------------------------------------------------- copy from the model */
  var SEX_HE = { female: 'אישה', male: 'גבר' };
  function renderCopy() {
    var t = M.t, inp = M.inp, end = M.path[M.last];
    var losing = t.weeklyChangeKg.value < 0;
    var pctWeek = Math.abs(t.weeklyChangeKg.value) / inp.weightKg * 100;
    put('todayCap', 'היום · ' + nf1.format(inp.weightKg).replace(/\.0$/, '') + ' ק״ג');
    put('goalCap', 'היעד · ' + nf1.format(M.plan ? M.plan.targetKg : end.weightKg).replace(/\.0$/, '') + ' ק״ג');
    put('kcal', nf0.format(t.kcal.value));
    put('kcalWhy', 'הוצאה יומית של ' + nf0.format(t.tdee.value) + ' קק״ל (Mifflin-St Jeor כפול רמת הפעילות), ' +
      (losing ? 'פחות הגירעון' : 'ועוד העודף') + ' לקצב שנבחר.' + (t.floorApplied ? ' לא פחות מרצפת הבטיחות.' : ''));
    put('protein', nf0.format(t.proteinG.value));
    put('proteinWhy', t.proteinG.why.replace(/"/g, '״'));
    put('weekly', nf2.format(Math.round(Math.abs(t.weeklyChangeKg.value) * 100) / 100));
    var lifted = M.plan && M.plan.targetKg > inp.targetKg + 0.05;
    put('weeklyWhy', (losing
      ? nf2.format(Math.round(pctWeek * 100) / 100) + '% ממשקל הגוף בשבוע. התקרה הבטוחה עבורך: ' + nf2.format(E.maxLossPct(M.profile)) + '%.'
      : nf2.format(Math.round(pctWeek * 100) / 100) + '% ממשקל הגוף בשבוע, כדי שרוב העלייה תהיה שריר.') +
      (lifted ? ' היעד הועלה ל-' + nf1.format(M.plan.targetKg) + ' ק״ג, המשקל הבריא המינימלי לגובה.' : ''));
    put('todayKg', nf1.format(inp.weightKg));
    put('todayBf', nf1.format(M.bf));
    put('weeksB', nf0.format(M.goalWeeks));
    var tgt = nf1.format(M.plan ? M.plan.targetKg : end.weightKg).replace(/\.0$/, '');
    put('closeH', inp.mine
      ? 'התכנית שלך ל-' + tgt + ' ק״ג מחושבת. עכשיו בונים אותה עם התפריט והאימונים.'
      : 'התכנית ל-' + tgt + ' ק״ג כבר מחושבת. חסרים רק המספרים שלך.');
    put('sample', (inp.mine ? 'המספרים שלך: ' : 'דוגמה: ') + SEX_HE[inp.sex] + ', ' + inp.age + ', ' + inp.heightCm + ' ס״מ, ' +
      nf1.format(inp.weightKg).replace(/\.0$/, '') + ' ק״ג, יעד ' + tgt);
    drawFig(figs.today, M.todayW, 'data-p');
    var trace = E.bodyPaths(M.todayW, M.profile.sex);
    var tr = figs.goal.querySelectorAll('[data-t]');
    tr[0].setAttribute('d', trace.body); tr[1].setAttribute('d', trace.arms[0]); tr[2].setAttribute('d', trace.arms[1]);
    drawTicks();
    lastKey = '';
  }

  /* ---------------------------------------------------------------- the frame */
  var lastKey = '', lastShape = -2, lastWeek = -1;
  var mx = 0, my = 0, tmx = 0, tmy = 0;

  function frame() {
    var r = act.getBoundingClientRect();
    var travel = Math.max(r.height - window.innerHeight, 1);
    var p = clamp(-r.top / travel, 0, 1);

    var hout = seg(p, 0.02, 0.11);
    var rec = clamp(seg(p, 0.085, 0.13) - seg(p, 0.47, 0.53), 0, 1);
    var pkRaw = seg(p, 0.585, 0.86);
    var cl = ease(seg(p, 0.875, 0.94));
    var div = (0.5 - 0.12 * ease(pkRaw)) * (1 - cl);

    // the goal body: the goal itself in the opening, then week 0 onward once it has receded
    var shapeX = p < 0.46 ? -1 : pkRaw * M.last;
    if (Math.abs(shapeX - lastShape) > 0.004) {
      drawFig(figs.goal, shapeX < 0 ? M.widths[M.last] : widthsAt(shapeX), 'data-p');
      lastShape = shapeX;
    }
    var wi = shapeX < 0 ? 0 : Math.round(shapeX);
    var week = calWeek(wi);
    if (week !== lastWeek) {
      var pt = M.path[wi];
      put('week', nf0.format(week));
      put('weekLab', 'שבוע ' + nf0.format(week));
      put('weekKg', nf1.format(pt.weightKg));
      put('weekBf', nf1.format(pt.bodyFatPct));
      put('weekLean', nf1.format(pt.weightKg * (1 - pt.bodyFatPct / 100)));
      var d = new Date(M.start.getTime() + week * 7 * 864e5);
      put('weekDate', week ? fmtDate(d) : 'היום');
      var on = Math.round(pkRaw * (ticks.length - 1));
      ticks.forEach(function (l, i) { l.classList.toggle('on', i <= on && shapeX >= 0); });
      lastWeek = week;
    }

    if (finePointer && !reduce) { mx += (tmx - mx) * 0.08; my += (tmy - my) * 0.08; }
    var key = [div.toFixed(4), hout.toFixed(3), rec.toFixed(3), pkRaw.toFixed(3), cl.toFixed(3), mx.toFixed(3), my.toFixed(3)].join('|');
    if (key !== lastKey) {
      var s = stage.style;
      s.setProperty('--div', div.toFixed(4));
      s.setProperty('--hout', hout.toFixed(3));
      s.setProperty('--rec', rec.toFixed(3));
      s.setProperty('--pk', pkRaw.toFixed(3));
      s.setProperty('--cl', cl.toFixed(3));
      s.setProperty('--mx', mx.toFixed(3));
      s.setProperty('--my', my.toFixed(3));
      // what actually paints, for the verification harness
      stage.setAttribute('data-sc-verify-state', [div.toFixed(3), hout.toFixed(2), rec.toFixed(2), week, cl.toFixed(2)].join('|'));
      // the close is an authored, resolved hold: today is gone and the goal stands still with its action
      stage.setAttribute('data-sc-verify-hold', cl >= 1 && p > 0.95 ? 'true' : 'false');
      lastKey = key;
    }
    requestAnimationFrame(frame);
  }

  if (finePointer && !reduce) {
    stage.addEventListener('pointermove', function (e) {
      tmx = (e.clientX / window.innerWidth) * 2 - 1;
      tmy = (e.clientY / window.innerHeight) * 2 - 1;
    }, { passive: true });
    stage.addEventListener('pointerleave', function () { tmx = 0; tmy = 0; });
  }

  /* ---------------------------------------------------------------- the signature: your numbers */
  var sheet = document.getElementById('sheet');
  var form = document.getElementById('mineForm');
  var err = document.getElementById('mineErr');
  var mine = document.getElementById('mine');
  var num = function (v) { return parseFloat(String(v).replace(',', '.')); };

  if (sheet && typeof sheet.showModal === 'function') {
    mine.hidden = false;
    mine.addEventListener('click', function () { err.textContent = ''; sheet.showModal(); });
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var submitter = e.submitter;
      if (submitter && submitter.value === 'cancel') { sheet.close(); return; }
      var f = new FormData(form);
      var next = {
        sex: f.get('sex') === 'male' ? 'male' : 'female',
        age: Math.round(num(f.get('age'))), heightCm: Math.round(num(f.get('height'))),
        weightKg: one(num(f.get('weight'))), targetKg: one(num(f.get('target'))),
        activity: String(f.get('activity') || 'moderate'), strength: f.get('strength') === 'on', mine: true
      };
      var bad =
        !(next.age >= 18 && next.age <= 90) ? 'גיל בין 18 ל-90.' :
        !(next.heightCm >= 130 && next.heightCm <= 220) ? 'גובה בין 130 ל-220 ס״מ.' :
        !(next.weightKg >= 35 && next.weightKg <= 250) ? 'משקל בין 35 ל-250 ק״ג.' :
        !(next.targetKg >= 35 && next.targetKg <= 250) ? 'משקל יעד בין 35 ל-250 ק״ג.' :
        Math.abs(next.targetKg - next.weightKg) < 1 ? 'היעד קרוב מדי למשקל של היום. נסו יעד שרחוק לפחות ק״ג אחד.' : '';
      if (bad) { e.preventDefault(); err.textContent = bad; return; }
      var cand = compute(next);
      if (!cand.plan) {
        e.preventDefault();
        var floor = E.minHealthyWeight(next.heightCm);
        err.textContent = next.targetKg < next.weightKg && next.weightKg - floor < 1
          ? 'המשקל של היום כבר קרוב למשקל הבריא המינימלי לגובה הזה (' + nf1.format(floor) + ' ק״ג). PRIME לא בונה תכנית ירידה מתחתיו.'
          : 'לא ניתן לבנות תחזית למספרים האלה. כדאי לבדוק אותם שוב.';
        return;
      }
      input = next;
      M = cand;
      sheet.close();
      renderCopy();
      lastShape = -2; lastWeek = -1;
    });
  }

  M = compute(input);
  renderCopy();
  requestAnimationFrame(frame);
})();
