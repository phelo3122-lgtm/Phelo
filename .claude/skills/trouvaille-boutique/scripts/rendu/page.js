// Captures ou mesure de lisibilité de l'accueil avec la section de la copie. Usage : voir commun.js
const {chromium,D,lire,base,cache,reglages,erreur}=require('./commun.js');const poser=require('./poser_accueil.js');
const a=process.argv.slice(2),mesurer=a[0]==='contraste'&&a.shift(),mode=a[0]||'telephone',tel=mode==='telephone',l=+(a[1]||(tel?390:1366)),h=+(a[2]||(tel?664:768));
(async()=>{const b=await chromium.launch(),c=await b.newContext({...reglages(tel,l,h,mesurer?1:2),storageState:D+'/etat.json'}),p=await c.newPage(),err=[];p.on('pageerror',e=>err.push(String(e).slice(0,120)));
await p.route(base,r=>r.fulfill({status:200,contentType:'text/html; charset=utf-8',body:poser(lire('accueil-en-ligne.html'),JSON.parse(lire('videos.json')))}));
await p.goto(base,{waitUntil:'domcontentloaded',timeout:30000});await p.addStyleTag({content:cache});
if(mesurer){await p.waitForTimeout(2500);
const z=await p.evaluate(()=>{const r=document.createRange(),o={};for(const [k,s] of [['titre','.hero h1'],['ligne','.hero p']]){r.selectNodeContents(document.querySelector(s));const q=r.getBoundingClientRect();o[k]={x:Math.round(q.left),y:Math.round(q.top),width:Math.round(q.width),height:Math.round(q.height)}}document.querySelector('.hero__content-wrapper').style.visibility='hidden';return o});
const duree=await p.evaluate(()=>[...document.querySelectorAll('.hero video')].find(v=>v.offsetParent).duration);const pg=await c.newPage();await pg.goto('about:blank');
const mesure=(b64)=>pg.evaluate(async b64=>{const i=new Image();i.src='data:image/png;base64,'+b64;await i.decode();const c=document.createElement('canvas');c.width=i.width;c.height=i.height;const g=c.getContext('2d');g.drawImage(i,0,0);const d=g.getImageData(0,0,c.width,c.height).data;
 const lin=v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4};const lum=(r,g,b)=>.2126*lin(r)+.7152*lin(g)+.0722*lin(b);const T=lum(246,238,227);const l=[];for(let k=0;k<d.length;k+=4)l.push((T+.05)/(lum(d[k],d[k+1],d[k+2])+.05));l.sort((a,b)=>a-b);return[l[Math.floor(l.length*.02)],l[Math.floor(l.length*.5)]]},b64);
const pire={titre:[99,0],ligne:[99,0]};for(let t=0;t<duree;t+=.5){await p.evaluate(async t=>{const v=[...document.querySelectorAll('.hero video')].find(v=>v.offsetParent);v.pause();await new Promise(r=>{v.onseeked=r;v.currentTime=t;setTimeout(r,1200)});await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))},Math.min(t+.01,duree-.05));
 for(const k in z){const m=await mesure((await p.screenshot({clip:z[k]})).toString('base64'));if(m[0]<pire[k][0])pire[k]=[+m[0].toFixed(2),+t.toFixed(1),'médiane '+m[1].toFixed(2)]}}
console.log(mode,l,h,'pire contraste (2 % des points les plus clairs), instant :',JSON.stringify(pire),JSON.stringify(z));}else{
await p.waitForFunction(()=>[...document.querySelectorAll('.hero video')].some(v=>v.offsetParent&&v.readyState>=3),null,{timeout:20000}).catch(()=>console.log('vidéo pas prête'));
await p.waitForTimeout(1200);
const info=await p.evaluate(()=>{const R=e=>{if(!e)return null;const r=e.getBoundingClientRect();return[Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)]};const q=s=>document.querySelector('.hero '+s);
 return{entete:document.querySelector('#header-group')?.offsetHeight,hero:R(document.querySelector('.hero')),h1:R(q('h1')),taille:getComputedStyle(q('h1')).fontSize,couleur:getComputedStyle(q('h1')).color,p:R(q('p')),tp:getComputedStyle(q('p')).fontSize,bouton:R(q('a.button')),
 videos:[...document.querySelectorAll('.hero video')].filter(v=>v.offsetParent).map(v=>[R(v),v.readyState,v.paused,+v.currentTime.toFixed(1),v.videoWidth,v.videoHeight,v.currentSrc.slice(-40)]),suite:R(document.querySelector('.hero-wrapper')?.nextElementSibling),large:document.documentElement.scrollWidth}});
console.log(mode,l,h,JSON.stringify(info),err.length?'erreurs '+err.join(' | '):'');
for(const [k,t] of [['a',1.5],['b',4.5],['c',9.2]]){await p.evaluate(async t=>{for(const v of document.querySelectorAll('.hero video'))if(v.offsetParent){v.pause();await new Promise(r=>{v.onseeked=r;v.currentTime=Math.min(t,v.duration-.05)})}},t);await p.waitForTimeout(150);await p.screenshot({path:`${D}/${mode}-${l}-${k}.png`})}
}
await b.close()})().catch(erreur);
