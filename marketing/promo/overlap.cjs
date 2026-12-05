// Before rendering: scans the composition every 0.1 s and fails if a chip/seal overlaps the caption. usage: node overlap.cjs <workdir>
const { chromium } = require('playwright'); const fs = require('fs'); const W = process.argv[2];
(async () => {
  const tl = JSON.parse(fs.readFileSync(W + '/timeline.json', 'utf8'));
  const b = await chromium.launch({ args: ['--allow-file-access-from-files'] });
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await p.addInitScript((tl) => { window.TIMELINE = tl; }, tl);
  await p.goto('file://' + W + '/comp.html'); await p.evaluate(() => window.ready);
  let hits = 0;
  for (let t = 0; t < tl.total; t += 0.1) {
    const r = await p.evaluate((t) => { window.render(t); const c = document.querySelector('#caption .cap'); if (!c || +getComputedStyle(c).opacity < 0.1) return [];
      const a = c.getBoundingClientRect(); const out = [];
      document.querySelectorAll('.chip,.seal').forEach((n) => { if (!n.offsetParent && getComputedStyle(n).position !== 'fixed') {} const q = n.getBoundingClientRect(); let o = 1, e = n; while (e) { o *= +getComputedStyle(e).opacity; if (getComputedStyle(e).display === 'none') o = 0; e = e.parentElement; }
        if (o > 0.1 && q.width && q.left < a.right && q.right > a.left && q.top < a.bottom && q.bottom > a.top) out.push(n.innerText.trim()); });
      return out; }, t);
    if (r.length) { hits++; console.log(t.toFixed(1), r.join(' | ')); }
  }
  console.log('overlapping moments:', hits);
  if (hits) process.exitCode = 1;
  await b.close();
})();
