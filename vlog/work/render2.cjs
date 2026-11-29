const { chromium } = require('playwright'); const fs=require('fs');
const TL0=JSON.parse(fs.readFileSync('/workspace/prime/vlog/work/timeline2.json','utf8'));
const mode=process.argv[2]; const FPS=30;
(async()=>{
const browser=await chromium.launch();
async function mk(tl,m){const ctx=await browser.newContext({viewport:{width:1920,height:1080},deviceScaleFactor:1});const page=await ctx.newPage();
 await page.addInitScript(([t,m])=>{window.TL=t;window.MODE=m},[tl,m]); await page.goto('file:///workspace/prime/vlog/work/gfx2.html'); await page.evaluate(()=>window.ready); return page;}
async function run(tl,m,N,outdir,opaque,W=4,tfun=i=>(i+.5)/FPS){
  fs.mkdirSync(outdir,{recursive:true}); let blank=null;
  const pages=await Promise.all([...Array(W)].map(()=>mk(tl,m)));
  if(!opaque){blank=outdir+'_blank.png'; await pages[0].evaluate(()=>render(-5)); await pages[0].screenshot({path:blank,omitBackground:true});}
  await Promise.all(pages.map(async(page,w)=>{
    for(let i=w;i<N;i+=W){
      const t=tfun(i); const has=await page.evaluate(t=>render(t),t); const f=outdir+String(i+1).padStart(5,'0')+'.png';
      if(!has&&!opaque){ fs.copyFileSync(blank,f);}
      else await page.screenshot({path:f,omitBackground:!opaque});
    }}));
}
if(mode==='test'){ // test <abs times...> in 'all' mode, opaque
  const times=process.argv.slice(3).map(Number); const page=await mk(TL0,'all');
  for(const t of times){await page.evaluate(t=>render(t),t); await page.screenshot({path:`/workspace/prime/vlog/work/t2_${t.toFixed(2)}.png`,omitBackground:true});}
}else if(mode==='scene'){
  const ids=process.argv.slice(3);
  for(const id of ids){
    const g=TL0.gfx.find(x=>x.type=='photo'&&x.id===id); const D=g.t1-g.t0;
    const tl={...TL0,gfx:[{...g,t0:0,t1:D}],subs:[]};
    const N=Math.round(D*FPS); await run(tl,'scene',N,`/workspace/prime/vlog/work/scenes/${id}/`,true,4);
    console.log('scene',id,N);
  }
}else{ // overlay
  const N=Math.ceil(TL0.total*FPS); await run(TL0,'overlay',N,'/workspace/prime/vlog/work/gfx2/',false,4);
}
await browser.close();})();
