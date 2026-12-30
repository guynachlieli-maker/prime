#!/usr/bin/env node
/* Checks a cinematic page and photographs it: node shoot.cjs page.html outdir
   Writes outdir/desktop.png and outdir/phone.png (contact sheets, one frame per section) and prints a check list.
   Libraries are served from a local npm copy, so it works where the CDN is blocked. Needs playwright. */
const {chromium,devices}=require('playwright'),fs=require('fs'),path=require('path'),os=require('os'),{execSync}=require('child_process');
const page=path.resolve(process.argv[2]),out=path.resolve(process.argv[3]||'shots');fs.mkdirSync(out,{recursive:true});
const html=fs.readFileSync(page,'utf8'),lib=path.join(os.tmpdir(),'cinematic-libs');fs.mkdirSync(lib,{recursive:true});
const want=[...new Set([...html.matchAll(/cdn\.jsdelivr\.net\/npm\/((?:@[\w.-]+\/)?[\w.-]+@[\d.]+)/g)].map(m=>m[1]))];
const dirOf=n=>path.join(lib,'node_modules',n.replace(/(.)@[\d.]+$/,'$1'));
const miss=want.filter(n=>{try{return JSON.parse(fs.readFileSync(dirOf(n)+'/package.json')).version!==n.match(/@([\d.]+)$/)[1]}catch{return true}});
if(miss.length)execSync(`npm i --prefix "${lib}" --no-audit --no-fund ${miss.join(' ')}`,{stdio:'ignore'});
const type=f=>/\.css$/.test(f)?'text/css':/\.m?js$/.test(f)?'text/javascript':'application/octet-stream';

async function run(name,ctx){
  const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
  const c=await b.newContext(ctx),log=[],shots=[];
  await c.route('**cdn.jsdelivr.net/npm/**',r=>{const m=r.request().url().match(/npm\/((?:@[\w.-]+\/)?[\w.-]+@[\d.]+)\/(.*)$/),f=m&&path.join(dirOf(m[1]),m[2]);return f&&fs.existsSync(f)?r.fulfill({path:f,contentType:type(f),headers:{'access-control-allow-origin':'*'}}):r.abort()});
  const p=await c.newPage();
  p.on('pageerror',e=>log.push('ERROR '+e.message));p.on('console',m=>/error|warning/.test(m.type())&&!/GPU stall|GL Driver|WebGL/.test(m.text())&&log.push(m.type()+' '+m.text().slice(0,300)));
  await p.goto('file://'+page);
  const ready=await p.waitForFunction(()=>document.documentElement.classList.contains('ready'),null,{timeout:45000}).then(()=>1,()=>0);
  const info=await p.evaluate(()=>{const y=s=>{const e=document.querySelector(s);return e?e.getBoundingClientRect().top+scrollY:null},h=innerHeight,st=y('#inside'),mo=y('#motif')??y('#gears'),end=document.documentElement.scrollHeight-h;
    return {over:document.documentElement.scrollWidth-innerWidth,stops:[['hero',0],['open',st+(mo-st)*.5],['closed',mo-h*1.05],['parallax',mo+h*.1],['shop',y('#shop')],['shop2',y('#shop')+h*.7],['order',y('#order')],...[...document.querySelectorAll('.paper')].map((e,i)=>['paper'+i,e.getBoundingClientRect().top+scrollY]),['end',end]].map(([n,v])=>[n,Math.max(0,Math.min(end,v))])}});
  for(const [n,y] of info.stops){await p.evaluate(y=>scrollTo({top:y,behavior:'instant'}),y);await p.waitForTimeout(1500);shots.push([n,(await p.screenshot({type:'jpeg',quality:88})).toString('base64')])}
  // interactions
  // the template's own bag; pages that order another way (form, WhatsApp) are skipped here and need their own test
  const act=await p.evaluate(()=>{const q=s=>document.querySelector(s),r={};const card=q('.card[data-item="1"],.card[data-model="1"]');if(!card||!q('#cart'))return 'no bag on this page, test its order flow separately';card.click();r.pick=q('#name').textContent;q('#add').click();r.cartOpens=q('#cart').open;r.cart=q('#total').textContent;q('[data-drop]').click();r.empties=q('#sum').hidden;q('#closeCart').click();r.closes=!q('#cart').open;return r});
  console.log(`\n${name}: 3D ${ready?'ready':'NOT READY'} | sideways overflow ${info.over}px | ${JSON.stringify(act)}`);log.forEach(l=>console.log('  '+l));
  const v=p.viewportSize(),w=name==='phone'?300:760,s=await b.newPage({viewport:{width:name==='phone'?w*4+50:w*2+30,height:600}});
  await s.setContent(`<body style="margin:10px;display:flex;flex-wrap:wrap;gap:10px;background:#fff">${shots.map(([n,d])=>`<img title="${n}" style="width:${w}px;height:${w*v.height/v.width}px" src="data:image/jpeg;base64,${d}">`).join('')}`);
  await s.waitForTimeout(300);await s.screenshot({path:`${out}/${name}.png`,fullPage:true});await b.close();
}
Promise.all([run('desktop',{viewport:{width:1440,height:900}}),run('phone',{...devices['iPhone 13'],deviceScaleFactor:1})]).catch(e=>{console.error(e);process.exit(1)});
