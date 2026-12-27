// Rendu animé image par image (48 i/s, sans saccade) : node anime.js accueil|fiche → anime-<scène>.mp4
// Le film et le défilement sont posés à l'instant exact de chaque image, puis photographiés.
const {chromium,fs,D,lire,apercu,base,cache,reglages,erreur}=require('./commun.js');const {execSync}=require('child_process');const poser=require('./poser_accueil.js');
const scene=process.argv[2]||'accueil',FPS=48,DPR=1080/390;
const out=`${D}/anime-${scene}`;fs.rmSync(out,{recursive:true,force:true});fs.mkdirSync(out,{recursive:true});
const doux=x=>x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2;
(async()=>{const b=await chromium.launch();
const c=await b.newContext({...reglages(true,390,664,DPR),storageState:D+'/etat.json'});
// le bandeau d'annonces ne défile pas pendant la prise (chaque image prend plus de temps que dans la réalité)
await c.addInitScript(()=>{const s=window.setInterval;window.setInterval=(f,d,...a)=>d>=3000?0:s(f,d,...a);const t=window.setTimeout;window.setTimeout=(f,d,...a)=>d>=3000&&d<=10000?0:t(f,d,...a)});
const p=await c.newPage();const N=JSON.parse(lire('videos.json'));
if(scene==='accueil'){await p.route(base,r=>r.fulfill({status:200,contentType:'text/html; charset=utf-8',body:poser(lire('accueil-en-ligne.html'),N)}));await p.goto(base,{waitUntil:'domcontentloaded',timeout:30000})}
else await p.goto(apercu,{waitUntil:'domcontentloaded',timeout:30000});
await p.addStyleTag({content:cache+'html{scroll-behavior:auto!important}*{caret-color:transparent!important}@media (hover:none){.video-interaction-hint{opacity:0!important}}'});
await p.waitForTimeout(2500);
const cdp=await c.newCDPSession(p);await cdp.send('Animation.enable');await cdp.send('Animation.setPlaybackRate',{playbackRate:.2});
let n=0,film=0,liste=[];
const photo=async(fois=1)=>{const data=await p.screenshot({type:'jpeg',quality:94});const f=`${String(n++).padStart(5,'0')}.jpg`;fs.writeFileSync(`${out}/${f}`,data);liste.push([f,fois])};
const cale=(sel,t)=>p.evaluate(async([sel,t])=>{const v=[...document.querySelectorAll(sel)].filter(e=>e.getBoundingClientRect().width>1).pop();if(!v)return 'absente';if(!v.paused)v.pause();const u=(t%v.duration)+.004;
  if(Math.abs(v.currentTime-u)>.002)await new Promise(r=>{const f=()=>{v.removeEventListener('seeked',f);r()};v.addEventListener('seeked',f);v.currentTime=u;setTimeout(r,1500)});await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));return v.readyState},[sel,t]);
const point=(x,y,a)=>p.evaluate(([x,y,a])=>{let d=document.getElementById('doigt');if(!d){d=document.createElement('div');d.id='doigt';d.style.cssText='position:fixed;width:46px;height:46px;border-radius:50%;background:rgb(255 255 255/.55);border:2px solid rgb(59 36 24/.55);box-shadow:0 2px 10px rgb(0 0 0/.25);z-index:2147483647;pointer-events:none;margin:-23px 0 0 -23px';document.documentElement.append(d)}
  d.style.left=x+'px';d.style.top=y+'px';d.style.opacity=a;d.style.transform=`scale(${1.5-.6*a})`},[x,y,a]);
const joue=async(sel,s)=>{for(let i=0;i<Math.round(s*24);i++){await cale(sel,film);film+=1/24;await photo(2)}};
const glisse=async(y0,y1,s,sel)=>{const N=Math.round(s*FPS);for(let i=1;i<=N;i++){await p.evaluate(y=>scrollTo(0,y),y0+(y1-y0)*doux(i/N));if(sel&&i%2)await cale(sel,film);if(sel)film+=1/FPS;await photo()}};
const touche=async(x,y,sel,agit)=>{for(let i=1;i<=14;i++){await point(x,y,Math.min(1,i/8));if(sel&&i%2)await cale(sel,film);if(sel)film+=1/FPS;await photo()}if(agit)await agit();for(let i=8;i>=0;i--){await point(x,y,i/8);if(sel&&i%2)await cale(sel,film);if(sel)film+=1/FPS;await photo()}};
const pause=async s=>{await p.waitForTimeout(120);await photo(Math.round(s*FPS))};
const centre=sel=>p.evaluate(s=>{const e=[...document.querySelectorAll(s)].find(e=>e.getBoundingClientRect().width>1);const r=e.getBoundingClientRect();return[r.left+r.width/2,r.top+r.height/2]},sel);
if(scene==='accueil'){const V='.hero video';
  console.log('état du film',await cale(V,0));
  await joue(V,7.9);const [x,y]=await centre('.hero a.button');await touche(x,y,V)}
else{const G='slideshow-slides';
  await pause(1.0);
  await p.evaluate(s=>{const g=document.querySelector(s);g.style.scrollSnapType='none';g.style.scrollBehavior='auto'},G);
  for(let i=1;i<=26;i++){await p.evaluate(([s,x])=>{document.querySelector(s).scrollLeft=x},[G,390*doux(i/26)]);await photo()}
  await p.evaluate(s=>{document.querySelector(s).style.scrollSnapType=''},G);await pause(.4);
  const V='media-gallery deferred-media video';await touche(195,300,null,async()=>{await p.locator('media-gallery deferred-media .deferred-media__poster-button:visible').first().click({force:true});await p.mouse.move(3,660);await p.waitForTimeout(1800);console.log('film de la fiche',await cale(V,0))});
  await joue(V,5.6);await glisse(0,430,1.1,V);await pause(.5);
  const t=await centre('.variant-option label:has(input[value^="42"])').catch(()=>null);if(t){await touche(t[0],t[1],null,async()=>{await p.mouse.click(t[0],t[1]);await p.mouse.move(3,660);await p.waitForTimeout(1800);await p.evaluate(()=>scrollTo(0,430))});await pause(.7)}
  for(const [nom,txt] of [['Prénoms','Léa & Tom'],['Date','14 février 2025'],['Heure','21 h 30'],['Ville et pays','Paris, France'],['Phrase','Le soir où tout a commencé']]){const l=p.locator(`input[name="properties[${nom}]"]`).first();
    const y=await l.evaluate(e=>e.getBoundingClientRect().top);if(y>400){const a=await p.evaluate(()=>scrollY);await glisse(a,a+y-250,.55,null)}
    for(let k=1;k<=txt.length;k+=2){await l.evaluate((e,v)=>{e.focus({preventScroll:true});e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))},txt.slice(0,k+1));await photo(4)}}
  await p.evaluate(()=>document.activeElement&&document.activeElement.blur());const a=await p.evaluate(()=>scrollY);const [cx,cy]=await centre('input[name="properties[Vérification]"]');await glisse(a,a+cy-360,.5,null);const q=await centre('input[name="properties[Vérification]"]');
  await touche(q[0],q[1],null,async()=>{await p.locator('input[name="properties[Vérification]"]').first().evaluate(e=>{if(!e.checked)e.click()})});await pause(1.4)}
fs.writeFileSync(out+'/liste.txt',liste.map(([f,k])=>`file '${f}'\nduration ${(k/FPS).toFixed(6)}`).join('\n')+`\nfile '${liste.at(-1)[0]}'\n`);
console.log(scene,n,'photos',(liste.reduce((s,[,k])=>s+k,0)/FPS).toFixed(2),'s');await b.close();
execSync(`ffmpeg -v error -y -f concat -safe 0 -i liste.txt -vf "fps=${FPS},scale=1080:1838,format=yuv420p" -c:v libx264 -preset veryfast -crf 14 ../anime-${scene}.mp4`,{cwd:out,stdio:'inherit'})
})().catch(erreur);
