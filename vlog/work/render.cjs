const { chromium } = require('playwright');
const fs=require('fs');
const TL=JSON.parse(fs.readFileSync('/workspace/prime/vlog/work/timeline.json','utf8'));
const mode=process.argv[2]; const FPS=30;
(async()=>{const browser=await chromium.launch();
async function mk(){const ctx=await browser.newContext({viewport:{width:1920,height:1080},deviceScaleFactor:1});const page=await ctx.newPage();
 await page.addInitScript(tl=>{window.TL=tl},TL); await page.goto('file:///workspace/prime/vlog/work/gfx.html'); await page.evaluate(()=>window.ready); return page;}
if(mode==='test'){
  const times=process.argv.slice(3).map(Number); const page=await mk();
  for(const t of times){await page.evaluate(t=>render(t),t); await page.screenshot({path:`/workspace/prime/vlog/work/test_${t.toFixed(2)}.png`,omitBackground:true});}
}else{
  const out='/workspace/prime/vlog/work/gfx/'; fs.mkdirSync(out,{recursive:true});
  const N=Math.ceil(TL.total*FPS); const W=4; let blank=null;
  const pages=await Promise.all([...Array(W)].map(mk));
  await Promise.all(pages.map(async(page,w)=>{
    for(let i=w;i<N;i+=W){
      const t=(i+0.5)/FPS; const has=await page.evaluate(t=>render(t),t); const f=out+String(i+1).padStart(5,'0')+'.png';
      if(!has){ if(!blank){blank=out+'_blank.png'; if(!fs.existsSync(blank)) await page.screenshot({path:blank,omitBackground:true});} fs.copyFileSync(blank,f);}
      else await page.screenshot({path:f,omitBackground:true});
      if(i%150<W) console.log('frame',i,'/',N);
    }}));
}
await browser.close();
})();
