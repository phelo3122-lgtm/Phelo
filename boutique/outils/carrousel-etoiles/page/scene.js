{
// Carrousel « un ciel par moment » : le défilement du rail (natif) pilote toute la scène.
// Le fond est peint sur un canevas, l'affiche, les étoiles et les objets sur un autre, au-dessus des titres.
const $ = s => document.querySelector(s), hero = $('#hero'), rail = $('#rail'), place = $('#place');
const calme = matchMedia('(prefers-reduced-motion:reduce)').matches;

// ---------- les trois moments ----------
// objets : image, x et y (en largeurs d'affiche, depuis son centre), taille, profondeur en points, angle, flou
const M = [
  { style: 'brun', fond: ['#9A7350', '#573A25', '#2A180F'], encre: '#F6EEE3', doux: '#DCC9B4', bouton: '#9CC4E8', sur: '#3B2418', vol: '#FFE7BD', ombre: '#160B05',
    objets: [['etoile-or', -.60, -.50, .33, 70, 0], ['coeur-bleu', .55, -.53, .47, 150, 0], ['lettre', .60, .33, .50, 90, 0], ['tasse', -.56, .50, .50, 170, 0],
             ['perle-caramel', -.64, .06, .085, 40, 0], ['perle-creme', .60, -.08, .07, 60, 0], ['coeur-caramel', -1.02, .30, .62, 430, -14, 1]] },
  { style: 'creme', fond: ['#FFFBF4', '#F4E8D8', '#E1CDB4'], encre: '#3B2418', doux: '#6B4F3A', bouton: '#3B2418', sur: '#F6EEE3', vol: '#BE8038', ombre: '#5A3A22',
    objets: [['ballon', .60, -.36, .66, 60, 0], ['lune', -.55, -.53, .50, 150, 0], ['nuage', .53, .56, .56, 150, 0], ['tetine', -.58, .46, .43, 170, 0],
             ['etoile-brune', -.63, .04, .16, 40, 12], ['perle-bleue', .61, .12, .08, 60, 0], ['nuage', -1.06, .30, .85, 430, 0, 1]] },
  { style: 'bleu', fond: ['#DCECFA', '#AFD1EF', '#82B0DA'], encre: '#3B2418', doux: '#4A3022', bouton: '#3B2418', sur: '#F6EEE3', vol: '#FFFFFF', ombre: '#23405C',
    objets: [['fleur', -.56, -.51, .54, 150, 0], ['coeur-brun', .56, -.50, .38, 80, 0], ['cadeau', .56, .50, .60, 170, 0], ['fleur', -.60, .50, .30, 90, 40],
             ['perle-creme', -.63, .05, .09, 40, 0], ['perle-caramel', .62, .04, .08, 60, 0], ['fleur', -1.04, .30, .72, 430, 20, 1]] }];
const N = M.length;
const memo = {}, rvb = h => memo[h] ??= [1, 3, 5].map(k => parseInt(h.slice(k, k + 2), 16) / 255), mel = (a, b, t) => a.map((v, k) => v + (b[k] - v) * t);
const borne = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), doux = t => (t = borne(t), t * t * (3 - 2 * t));
const css = c => `rgb(${c.map(v => Math.round(v * 255)).join()})`;

// ---------- la suite de la page ----------
const CARTES = [['La rencontre', 'Léa & Tom, à Paris', 'brun', 'coeur-bleu', 'etoile-or', '#94664A', '#3B2418', '#F6EEE3', '#9CC4E8', '#3B2418'],
  ['La naissance', 'Inès, à Marseille', 'creme', 'ballon', 'lune', '#FFFBF4', '#EADBC6', '#3B2418', '#3B2418', '#F6EEE3'],
  ['Pour maman', 'Maman, à Lyon', 'bleu', 'cadeau', 'fleur', '#DCECFA', '#96BFE4', '#3B2418', '#3B2418', '#F6EEE3']];
$('#cartes').innerHTML = CARTES.map(([t, s, c, o, o2, a, b, e, f, g]) => `<article style="--a:${a};--b:${b};--t:${e};--f:${f};--g:${g}">
  <img class="aff" src="affiche-${c}.webp" width="720" height="1018" alt="Affiche carte du ciel, ${t.toLowerCase()}" loading="lazy"><img class="obj" src="${o}.webp" alt="" loading="lazy"><img class="obj2" src="${o2}.webp" alt="" loading="lazy">
  <h3>${t}</h3><p>${s}</p><button class="bouton">Voir ce ciel</button></article>`).join('');
const etoile = '<svg viewBox="0 0 24 24"><path d="M12 0c1.200 7.200 4.800 10.800 12 12-7.200 1.200-10.800 4.800-12 12-1.200-7.200-4.800-10.800-12-12C7.200 10.800 10.800 7.200 12 0z"/></svg>';
$('#defile div').innerHTML = Array(4).fill(['La rencontre', 'La naissance', 'Pour maman', 'Le mariage'].map(t => `<span>${t}${etoile}</span>`).join('')).join('');

// ---------- commandes ----------
const larg = () => rail.clientWidth || 1, ronds = [...document.querySelectorAll('#choix .rond')];
const aller = i => rail.scrollTo({ left: borne(i, 0, N - 1) * larg(), behavior: calme ? 'auto' : 'smooth' });
let courant = -1, aTouche = false;
const touche = () => { if (!aTouche) { aTouche = true; $('#aide').classList.add('fini'); } };
ronds.forEach((b, i) => b.onclick = () => { touche(); aller(i); });
$('#avant').onclick = () => { touche(); aller(courant - 1); };
$('#apres').onclick = () => { touche(); aller(courant + 1); };
addEventListener('keydown', e => { if ((e.key === 'ArrowRight' || e.key === 'ArrowLeft') && e.target.type !== 'radio') { e.preventDefault(); touche(); aller(courant + (e.key === 'ArrowRight' ? 1 : -1)); } });
document.querySelectorAll('#cartes button').forEach((b, i) => b.onclick = () => { hero.scrollIntoView(); touche(); aller(i); });
const FORMATS = [.90, .95, 1]; let format = FORMATS[0];                     // l'affiche grandit avec la taille choisie
$('#tailles').onchange = e => { $('#prix').textContent = e.target.value; format = FORMATS[+e.target.id.slice(1) - 1]; };
let minute; $('#creer').onclick = () => { const m = $('#mot'); m.textContent = 'Dans la boutique, ce bouton ouvrira la fiche pour écrire la date, la ville et les prénoms.'; m.classList.add('vu'); clearTimeout(minute); minute = setTimeout(() => m.classList.remove('vu'), 3800); };
rail.addEventListener('touchstart', touche, { passive: true });
rail.addEventListener('wheel', e => { if (Math.abs(e.deltaX) > 4) touche(); }, { passive: true });
let tire = null, souris = [0, 0], sourisD = [0, 0];                        // à la souris : on attrape et on tire
rail.addEventListener('pointerdown', e => { if (e.pointerType === 'mouse') { tire = { x: e.clientX, s: rail.scrollLeft, d: 0 }; rail.classList.add('tire'); } });
addEventListener('pointermove', e => {
  if (e.pointerType !== 'mouse') return;
  const r = hero.getBoundingClientRect(); souris = [borne((e.clientX - r.left) / r.width) * 2 - 1, borne((e.clientY - r.top) / r.height) * 2 - 1];
  if (tire) { tire.d = e.clientX - tire.x; rail.scrollLeft = tire.s - tire.d; if (Math.abs(tire.d) > 6) touche(); }
});
addEventListener('pointerup', () => {
  if (!tire) return;
  const d = tire.d, i = Math.round(tire.s / larg()); tire = null; aller(i + (Math.abs(d) > 50 ? -Math.sign(d) : 0));
  setTimeout(() => { if (!tire) rail.classList.remove('tire'); }, calme ? 0 : 650);
});

// si la page est mise à jour pendant qu'on la regarde, on garde le moment et la taille choisis
const vif = window.claude?.hot, reprendre = d => { if (d?.taille) document.getElementById(d.taille)?.click(); if (d?.moment) requestAnimationFrame(() => { rail.scrollLeft = d.moment * larg(); }); };
vif?.snapshot?.(() => ({ moment: courant, taille: $('#tailles :checked').id }));
vif?.ready ? vif.ready(reprendre) : reprendre(vif?.data);

// ---------- couleurs et titres : suivent le doigt ----------
const T = [...document.querySelectorAll('#titres > div')]; T.forEach((e, k) => e.style.color = M[k].encre);
function habiller(p) {
  const W = larg();
  const grand = innerWidth >= 900;                                         // sur ordinateur, le titre reste dans sa colonne
  T.forEach((e, i) => { const d = i - p, a = Math.abs(d); e.style.transform = `translate3d(${(d * W * (grand ? .16 : 1)).toFixed(1)}px,0,0)`; e.style.opacity = borne(grand ? 1.1 - a * 2.6 : 1.25 - a * 1.35).toFixed(3); e.style.visibility = a < (grand ? .43 : .93) ? 'visible' : 'hidden'; });
  const c = Math.round(p);
  if (c !== courant) { courant = c; ronds.forEach((r, k) => r.setAttribute('aria-current', k === c)); $('#avant').style.opacity = c ? 1 : .3; $('#apres').style.opacity = c < N - 1 ? 1 : .3; hero.style.setProperty('--img', `url(affiche-${M[c].style}.webp)`); }
}

// chaque bouton ou texte change de couleur au moment où l'arc passe sur lui
const ARC = w => w * .34 + 40;                                               // courbure de l'arc, la même que dans le fond
const ELEMENTS = [...hero.querySelectorAll('.logo, header span, .rond, .fleche, fieldset label, .payer p, .bouton')].map(e => ({ e, f: .5 }));
function placer() {                                                         // à quel moment du glissement l'arc atteint chaque élément
  const r = hero.getBoundingClientRect(), s = ARC(r.width);
  ELEMENTS.forEach(o => { const q = o.e.getBoundingClientRect(), x = q.left - r.left + q.width / 2, y = (q.top - r.top + q.height / 2) / r.height * 2 - 1; o.f = borne((r.width + 4 + s * y * y - x) / (r.width + s + 8), .06, .94); o.t = -1; });
}
function colorer(p) {
  const i = Math.min(N - 2, Math.floor(p)), a = M[i], b = M[i + 1];
  for (const o of ELEMENTS) {
    const t = i + doux((p - i - o.f) / .10 + .5); if (t === o.t) continue; o.t = t;
    for (const [n, k] of [['--encre', 'encre'], ['--doux', 'doux'], ['--bouton', 'bouton'], ['--bouton-encre', 'sur']]) o.e.style.setProperty(n, css(mel(rvb(a[k]), rvb(b[k]), t - i)));
  }
}

// ---------- WebGL ----------
const opt = { alpha: true, premultipliedAlpha: true, antialias: false, powerPreference: 'high-performance' };
const cF = $('#fond'), cC = $('#ciel'), gF = cF.getContext('webgl2', { alpha: false, antialias: false }), gl = cC.getContext('webgl2', opt);
if (gF) { gF.clearColor(...rvb('#573A25'), 1); gF.clear(gF.COLOR_BUFFER_BIT); }        // brun dès la première image, jamais de noir
function prog(g, v, f) {
  const p = g.createProgram();
  for (const [t, s] of [[g.VERTEX_SHADER, v], [g.FRAGMENT_SHADER, f]]) { const o = g.createShader(t); g.shaderSource(o, '#version 300 es\nprecision highp float;\n' + s); g.compileShader(o); if (!g.getShaderParameter(o, g.COMPILE_STATUS)) throw Error(g.getShaderInfoLog(o)); g.attachShader(p, o); }
  ['a', 'b', 'h', 's', 'k'].forEach((n, i) => g.bindAttribLocation(p, i, n)); g.linkProgram(p);
  if (!g.getProgramParameter(p, g.LINK_STATUS)) throw Error(g.getProgramInfoLog(p));
  const u = {}; for (let i = 0; i < g.getProgramParameter(p, g.ACTIVE_UNIFORMS); i++) { const n = g.getActiveUniform(p, i).name; u[n] = g.getUniformLocation(p, n); }
  return { p, u };
}

let tour = 0;
function demarrer(ciels) {
  const moi = ++tour;
  // fond : dégradé rond, et la couleur suivante qui entre avec un grand arc
  const F = prog(gF, 'in vec2 a;void main(){gl_Position=vec4(a*2.,0.,1.);}', `
    uniform vec2 dim,foyer;uniform float f,ray;uniform vec3 A0,A1,A2,B0,B1,B2;out vec4 c;
    vec3 d(vec3 a,vec3 b,vec3 e,float r){return mix(mix(a,b,smoothstep(.16,.86,r)),e,smoothstep(.62,1.4,r));}
    void main(){vec2 x=vec2(gl_FragCoord.x,dim.y-gl_FragCoord.y);float r=length((x-foyer)/vec2(1.,1.12))/ray;
      float sag=dim.x*.34+40.,y=(x.y-dim.y*.5)/(dim.y*.5),bord=mix(dim.x+4.,-sag-4.,f)+sag*y*y,k=smoothstep(-1.,1.,x.x-bord);
      vec3 q=mix(d(A0,A1,A2,r),d(B0,B1,B2,r),k);
      float n=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));c=vec4(q+(n-.5)/255.,1.);}`);
  const coins = new Float32Array([-.5, -.5, .5, -.5, -.5, .5, .5, .5]);
  const plan = g => { const b = g.createBuffer(); g.bindBuffer(g.ARRAY_BUFFER, b); g.bufferData(g.ARRAY_BUFFER, coins, g.STATIC_DRAW); return b; };
  plan(gF); gF.enableVertexAttribArray(0); gF.vertexAttribPointer(0, 2, gF.FLOAT, false, 0, 0); gF.useProgram(F.p);

  // images en relief : affiche, objets, ombres
  const I = prog(gl, `in vec2 a;uniform vec3 o,ux,uy,ecran;out vec2 uv;void main(){vec3 P=o+a.x*ux+a.y*uy;uv=a+.5;gl_Position=vec4(P.x*2.*ecran.z/ecran.x,-P.y*2.*ecran.z/ecran.y,0.,ecran.z-P.z);}`, `
    in vec2 uv;uniform sampler2D t;uniform float alpha,lum,reflet;uniform int genre;uniform vec3 teinte;out vec4 c;
    vec4 flou(float l,float e){vec4 s=vec4(0.);for(int k=0;k<12;k++){float a=float(k)*2.39996,r=e*sqrt((float(k)+.5)/12.);s+=textureLod(t,uv+r*vec2(cos(a),sin(a)),l);}return s/12.;}
    void main(){
      if(genre==0){c=texture(t,uv);c.rgb*=lum;c*=alpha;}
      else if(genre==1){float s=flou(4.,.075).a*alpha;c=vec4(teinte*s,s);}
      else if(genre==2){vec2 q=smoothstep(vec2(0.),vec2(.24,.18),uv)*smoothstep(vec2(0.),vec2(.24,.18),1.-uv);float s=q.x*q.y*alpha;c=vec4(teinte*s,s);}
      else if(genre==3){c=flou(2.6,.06)*alpha;}
      else if(genre==4)c=texture(t,uv*lum)*alpha;
      else{c=texture(t,uv);vec2 T=vec2(1024.,1438.),d=min(uv*T-12.,(1.-uv)*T-12.);float b=min(d.x,d.y),px=max(fwidth(b),.6);
        float ligne=smoothstep(-.6*px,.4*px,b)*(1.-smoothstep(.9*px,2.*px,b)),q=uv.x+uv.y*.42-reflet;
        c.rgb=c.rgb*lum+c.a*(teinte*ligne*alpha+vec3(1.,.96,.9)*.075*exp(-q*q*14.));}}`);
  // traits des constellations : se dessinent du centre vers le bord
  const L = prog(gl, `in vec2 a;in vec4 s;uniform vec3 o,x,y,n,ecran;uniform float ep;out float v,k;
    void main(){k=length(mix(s.xy,s.zw,a.x+.5));vec3 A=o+122.*(s.x*x+s.y*y)+n*3.,B=o+122.*(s.z*x+s.w*y)+n*3.;
      vec2 p=A.xy*ecran.z/(ecran.z-A.z),q=B.xy*ecran.z/(ecran.z-B.z),d=normalize(q-p+vec2(1e-4,0.));v=a.y*2.;
      p=mix(p,q,a.x+.5)+vec2(-d.y,d.x)*v*ep;gl_Position=vec4(p.x*2./ecran.x,-p.y*2./ecran.y,0.,1.);}`, `
    in float v,k;uniform vec3 teinte;uniform float alpha,dessin;out vec4 c;void main(){float f=dessin*1.25-k,s=alpha*(1.-smoothstep(.35,1.,abs(v)))*smoothstep(0.,.05,f);
      c=vec4(mix(vec3(1.),teinte,smoothstep(.02,.24,f))*s,s);}`);
  // étoiles : posées sur l'affiche a, en vol, puis posées sur l'affiche b ; chacune est une traînée entre deux instants
  const E = prog(gl, `in vec3 a,b;in vec4 h;in vec2 k;
    uniform vec3 oA[2],xA[2],yA[2],nA[2],oB[2],xB[2],yB[2],nB[2],ecran,volA,volB;uniform vec2 f,zone,centre;uniform float temps,mm,dpr,passe,entree,gros,nb;out vec4 q;out vec4 l;
    vec3 lieu(int i,out float v,out float e,out float r0){
      float e0=clamp((f[i]-h.x*.40)/.60,0.,1.);e=e0*e0*(3.-2.*e0);v=pow(max(sin(3.14159*e0),0.),.75);
      vec3 p=mix(122.*(a.x*xA[i]+a.y*yA[i])+nA[i]*(3.+9.*h.z),122.*(b.x*xB[i]+b.y*yB[i])+nB[i]*(3.+9.*h.z),e);
      r0=(.05+mix(a.z,b.z,e))*mm*gros;float i0=clamp((entree-h.x*.35)/.65,0.,1.),t=pow(1.-i0,3.);
      v=max(v,min(1.,t*1.5));float th=v*(.9+1.7*h.y);p.xy=mat2(cos(th),sin(th),-sin(th),cos(th))*p.xy*(1.+v*(.10+1.15*h.z)+t*2.2);
      vec3 P=mix(oA[i],oB[i],e)+p;P.z+=v*(30.+520.*h.z*h.z);
      if(h.w>0.){vec3 w=vec3(centre+(h.xy-.5)*zone+12.*vec2(sin(temps*.21+h.y*40.),cos(temps*.17+h.x*40.)),60.+330.*h.z);
        w.x-=sin(6.28319*f[i])*zone.x*.1;w.xy*=(ecran.z-w.z)/ecran.z;P=mix(w,P,v);v=max(v,.62);r0=.5*mm*(1.+.8*h.z);}
      return P;}
    void main(){float v,e,r0,x,y,z;vec3 P=lieu(0,x,y,z),Q=lieu(1,v,e,r0);float g=ecran.z/(ecran.z-Q.z);
      vec2 d=Q.xy*g-P.xy*ecran.z/(ecran.z-P.z),c=P.xy*ecran.z/(ecran.z-P.z);float L=length(d);d=L>.01?d/L:vec2(1.,0.);
      float r=max(r0,.16*mm)*(1.+v*1.5)*g,m=.62/dpr,fin=min(1.,r/m);r=max(r,m);
      float eclat=smoothstep(.34,.72,r0/mm),halo=mix(1.9,4.2,max(eclat,smoothstep(.1,.6,v)*.8)),tw=1.-max(eclat,h.w)*.42*(.5+.5*sin(temps*(1.1+1.9*h.y)+h.z*40.));
      vec3 teinte=mix(vec3(1.,.976,.937),mix(volA,volB,smoothstep(.35,.65,e)),smoothstep(.12,.55,v));
      q=vec4(teinte,fin*fin*tw*mix(1.,.92,v)*sqrt(1.+nb*L/(1.6*r)));l=vec4((k.x+.5)*(L+2.*r*halo)-r*halo,k.y*2.*r*halo,L,r);
      c+=d*l.x+vec2(-d.y,d.x)*l.y;gl_Position=vec4(c.x*2./ecran.x,-c.y*2./ecran.y,0.,1.);
      if((v*(.35+h.z)>.42)!=(passe>.5)||Q.z>ecran.z*.9)gl_Position=vec4(3.,3.,0.,1.);}`, `
    in vec4 q,l;out vec4 c;
    float trace(float s){float L=max(l.z,.05*s);return exp(-l.y*l.y/(s*s))*s*(tanh(clamp(l.x/s,-9.,9.))-tanh(clamp((l.x-L)/s,-9.,9.)))/L;}
    void main(){float d=length(vec2(max(0.,max(-l.x,l.x-l.z)),l.y))/l.w,point=1.-smoothstep(.62,1.25,d)+.42*pow(max(0.,1.-d/4.2),2.4)*step(1.25,d);
      float s=min(mix(point,trace(.8*l.w)+.2*trace(2.2*l.w),smoothstep(.2,.8,l.z/l.w))*q.a,1.);c=vec4(q.rgb*s,s);}`);

  const bPlan = plan(gl), tampon = d => { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, d, gl.STATIC_DRAW); return b; };
  const lier = (b, i, n, div = 0) => { gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, gl.FLOAT, false, 0, 0); gl.vertexAttribDivisor(i, div); };
  const nE = ciels[0].etoiles.length / 3, LIBRES = 46;
  const D = M.map(m => {
    const c = ciels.find(c => c.style === m.style), e = new Float32Array(c.etoiles.length), t = new Float32Array(c.traits.length);
    for (let i = 0; i < e.length; i += 3) { e[i] = c.etoiles[i] / 1e4; e[i + 1] = c.etoiles[i + 1] / 1e4; e[i + 2] = c.etoiles[i + 2] / 1e3; }
    for (let i = 0; i < t.length; i++) t[i] = c.traits[i] / 1e4;
    return { e: tampon(e), t: tampon(t), n: t.length / 4 };
  });
  let graine = 7; const hasard = () => (graine = (graine * 16807) % 2147483647) / 2147483647;
  const H = new Float32Array(nE * 4); for (let i = 0; i < nE; i++) { H.set([hasard(), hasard(), hasard(), i >= nE - LIBRES ? 1 : 0], i * 4); } const bH = tampon(H);
  const vaoI = gl.createVertexArray(); gl.bindVertexArray(vaoI); lier(bPlan, 0, 2);
  const vaoL = D.map(d => { const v = gl.createVertexArray(); gl.bindVertexArray(v); lier(bPlan, 0, 2); lier(d.t, 3, 4, 1); return v; });
  const vaoE = D.slice(1).map((d, i) => { const v = gl.createVertexArray(); gl.bindVertexArray(v); lier(D[i].e, 0, 3, 1); lier(d.e, 1, 3, 1); lier(bH, 2, 4, 1); lier(bPlan, 4, 2); return v; });

  // images
  const tex = {}, noms = new Set(M.flatMap(m => ['vide-' + m.style, ...m.objets.map(o => o[0])])); let pretes = 0;
  // lues par fetch puis en data: pour que la 3D accepte les images même dans un cadre protégé
  const lire = async n => { const r = await fetch(n + '.webp'); if (!r.ok) throw Error(n); const b = await r.blob(); return new Promise((ok, non) => { const f = new FileReader(); f.onload = () => ok(f.result); f.onerror = non; f.readAsDataURL(b); }); };
  noms.forEach(n => {
    const im = new Image(); im.decoding = 'async';
    im.onload = () => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, im); gl.generateMipmap(gl.TEXTURE_2D);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      tex[n] = { t, r: im.height / im.width }; pretes++; };
    im.onerror = () => { pretes++; }; lire(n).then(u => { im.src = u; }, im.onerror);
  });

  // ---------- taille de la scène ----------
  const pos = { a: { x: 0, v: 0 }, e: { x: 0, v: 0 } }, taille = { x: format, v: 0 };
  const flottant = gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float');
  let W = 1, Ht = 1, dpr = 1, maxDpr = 2.5, cx = 0, cy = 0, pw = 200, ecart = 1, bords = {}, zone = [1, 1], grand = false, cible = [], sale = true;
  function mesurer() {
    const r = hero.getBoundingClientRect(), q = place.getBoundingClientRect(); W = r.width; Ht = r.height; grand = innerWidth >= 900; dpr = Math.min(devicePixelRatio || 1, maxDpr);
    cC.width = Math.round(W * dpr); cC.height = Math.round(Ht * dpr); cF.width = Math.round(W); cF.height = Math.round(Ht);
    cx = q.left - r.left + q.width / 2 - W / 2; cy = q.top - r.top + q.height / 2 - Ht / 2;
    pw = Math.min(q.height / 1.4142, q.width * .66, 480); ecart = Math.max(W * .92, pw * 2.1);
    bords = { g: grand ? cx - q.width / 2 + 4 : -W / 2, d: W / 2, h: cy - q.height / 2 - 10, b: cy + q.height / 2 + (grand ? 30 : 8) };       // où les objets ont le droit d'aller
    zone = [grand ? q.width * 1.06 : W, q.height];
    cible.forEach(c => { gl.deleteFramebuffer(c.f); gl.deleteTexture(c.t); });
    cible = [gl.RGBA8, flottant ? gl.RGBA16F : gl.RGBA8].map(genre => { const t = gl.createTexture(), f = gl.createFramebuffer(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, 1, genre, cC.width, cC.height);
      for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
      gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); return { t, f }; });
    if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) maxFlou = 1;
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); sale = false; placer(); colorer(pos.a.x);
  }
  new ResizeObserver(() => { sale = true; }).observe(hero); new ResizeObserver(() => { sale = true; }).observe(place);

  // ---------- dessin ----------
  const LUM = [-.42, -.55, .72], vec = (u, v) => gl.uniform3fv(u, v);
  function repere(d, t, haut) {                                            // position et axes d'une affiche décalée de d
    const cl = borne(d, -1.4, 1.4), fy = -cl * .74 + (calme ? 0 : .10 * Math.sin(t * .62) + sourisD[0] * .16), fx = (calme ? 0 : .055 * Math.sin(t * .47 + 1) - sourisD[1] * .10) + haut * .9;
    const a = Math.cos(fy), b = Math.sin(fy), c = Math.cos(fx), s = Math.sin(fx);
    return { o: [cx + d * ecart, cy + haut * Ht * .75 + (calme ? 0 : Math.sin(t * .8) * pw * .012), -Math.abs(cl) * 210], x: [a, 0, -b], y: [b * s, c, a * s], n: [b * c, -s, a * c] };
  }
  const plus = (o, ...r) => o.map((v, k) => v + r.reduce((s, [d, m]) => s + d[k] * m, 0)), fois = (v, m) => v.map(x => x * m);
  let ecran;
  function quad(t, o, ux, uy, genre, alpha, lum = 1, teinte = [0, 0, 0]) { gl.bindTexture(gl.TEXTURE_2D, t); vec(I.u.o, o); vec(I.u.ux, ux); vec(I.u.uy, uy); gl.uniform1i(I.u.genre, genre); gl.uniform1f(I.u.alpha, alpha); gl.uniform1f(I.u.lum, lum); vec(I.u.teinte, teinte); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); }
  const imagesUI = () => { gl.useProgram(I.p); gl.bindVertexArray(vaoI); vec(I.u.ecran, ecran); };
  const TRANCHE = { brun: [.36, .27, .2], creme: [-.12, -.12, -.12], bleu: [.2, .16, .12] };
  const rebond = q => 1 + 2.2 * Math.pow(q - 1, 3) + 1.2 * Math.pow(q - 1, 2);
  function scene(a0, e0, a1, e1, v, t, ent) {                               // du premier au second instant ; affiches et objets sont dessinés au milieu
    const pA = (a0 + a1) / 2, pE = (e0 + e1) / 2;
    const pe = pw * taille.x, mm = pe / 297, gros = borne(2.05 - mm * .5, 1.25, 1.7), haut = Math.pow(1 - borne(ent / .62), 3);
    const R = M.map((_, i) => repere(i - pA, t, i ? 0 : haut)), vus = M.map((_, i) => Math.abs(i - pA) < 1.25);
    imagesUI();
    M.forEach((m, i) => {                                                    // affiches, avec leur ombre
      const T = tex['vide-' + m.style], r = R[i]; if (!vus[i] || !T) return;
      quad(T.t, plus(r.o, [r.n, -46], [[.1, 1, 0], pe * .11]), fois(r.x, pe * 1.36), fois(r.y, pe * 1.36 * 1.33), 2, m.style === 'brun' ? .62 : .42, 1, rvb(m.ombre));
      gl.uniform1f(I.u.reflet, .72 + r.n[0] * 1.7);
      quad(T.t, r.o, fois(r.x, pe * 1.024), fois(r.y, pe * 1.024 * T.r), 5, 1, .90 + .14 * (r.n[0] * LUM[0] + r.n[1] * LUM[1] + r.n[2] * LUM[2]), TRANCHE[m.style]);
    });
    gl.useProgram(L.p); vec(L.u.ecran, ecran); vec(L.u.teinte, rvb('#9CC4E8')); gl.uniform1f(L.u.ep, Math.max(.15 * mm, .22) + .5 / dpr / reduit);
    M.forEach((m, i) => {                                                    // constellations
      const d = Math.min(1 - borne(Math.abs(i - pE) / .17), i ? 1 : doux((ent - .56) / .44)), r = R[i]; if (!vus[i] || d <= 0) return;
      vec(L.u.o, plus(r.o, [r.y, -52 * mm])); vec(L.u.x, fois(r.x, mm)); vec(L.u.y, fois(r.y, mm)); vec(L.u.n, r.n); gl.uniform1f(L.u.dessin, d); gl.uniform1f(L.u.alpha, .62);
      gl.bindVertexArray(vaoL[i]); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, D[i].n);
    });
    const i0 = borne(Math.floor(pE + 1e-5), 0, N - 2), plat = f => new Float32Array(f.flat());
    const court = (x, fin) => fin + (x - fin) * .5, quand = [a0, a1].map(p => [i0, i0 + 1].map(i => repere(i - court(p, pos.a.x), t, i ? 0 : haut)));   // traînées deux fois plus courtes que le flou des objets
    const etoiles = passe => {
      gl.useProgram(E.p); vec(E.u.ecran, ecran);
      ['A', 'B'].forEach((k, n) => { const r = quand.map(q => q[n]); vec(E.u['o' + k + '[0]'], plat(r.map(r => plus(r.o, [r.y, -52 * mm])))); vec(E.u['x' + k + '[0]'], plat(r.map(r => fois(r.x, mm)))); vec(E.u['y' + k + '[0]'], plat(r.map(r => fois(r.y, mm)))); vec(E.u['n' + k + '[0]'], plat(r.map(r => r.n))); });
      vec(E.u.volA, rvb(M[i0].vol)); vec(E.u.volB, rvb(M[i0 + 1].vol));
      for (const [k, x] of Object.entries({ temps: t, mm, dpr: dpr * reduit, passe, entree: ent, gros, nb: instants })) gl.uniform1f(E.u[k], x);
      gl.uniform2f(E.u.f, borne(court(e0, pos.e.x) - i0), borne(court(e1, pos.e.x) - i0)); gl.uniform2fv(E.u.zone, zone); gl.uniform2f(E.u.centre, cx, cy); gl.bindVertexArray(vaoE[i0]); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, nE);
    };
    etoiles(0);
    imagesUI();                                                              // objets : les plus proches passent plus vite
    for (const ombres of [1, 0]) M.forEach((m, i) => m.objets.forEach(([n, x, y, s, z, a, fl], k) => {
      const d = i - pA, T = tex[n], X = d * ecart * (1 + z / 520); if (!T || (ombres && fl) || Math.abs(X) > W * 1.1 + pw * 1.4) return;
      const pres = ecran[2] / (ecran[2] - z), ph = k * 1.7 + i, large = fl && grand ? .62 : 1, demi = s * pw * .37 * pres * large;
      let ex = (cx + x * (grand ? 1.2 : 1) * pw) * pres, ey = (cy + y * pw) * pres;                                       // place à l'écran
      if (!fl) { ex = borne(ex, bords.g + demi * .7, bords.d - demi * .7); ey = borne(ey, bords.h + demi, bords.b - demi); }
      else if (grand) { ex = -W / 2 + demi * .35; ey = Ht / 2 - demi * .2; }
      const bx = ex / pres + sourisD[0] * z * -.07, by = ey / pres + (calme ? 0 : Math.sin(t * (.62 + .07 * k) + ph) * pw * .022) + sourisD[1] * z * -.05;
      const g = s * pw * 1.28 * large * Math.max(calme ? 1 : rebond(borne((ent - .26 - k * .05) / .34)), .001);
      const ang = (a + (calme ? 0 : Math.sin(t * .43 + ph) * 5) + d * (k % 2 ? 46 : -38) - borne(v * 5, -16, 16)) * Math.PI / 180, c = Math.cos(ang) * g, e = Math.sin(ang) * g;
      const o = [X + bx, by - Math.abs(d) * pw * .10 * (k % 3 - 1), z], ux = [c, e, 0], uy = [-e, c, 0];
      if (ombres) quad(T.t, [o[0] + z * .10 + pw * .012, o[1] + z * .20 + pw * .03, 6], fois(ux, 1.03), fois(uy, 1.03), 1, (m.style === 'brun' ? .50 : .30) * (1 - .55 * z / 460) * borne(g / (s * pw)), 1, rvb(m.ombre));
      else quad(T.t, o, ux, uy, fl ? 3 : 0, fl ? .96 : 1);
    }));
    etoiles(1);
  }

  function fond(i, f) {
    gF.viewport(0, 0, cF.width, cF.height); gF.uniform2f(F.u.dim, W, Ht); gF.uniform2f(F.u.foyer, W / 2 + cx, Ht / 2 + cy - pw * .1); gF.uniform1f(F.u.f, f); gF.uniform1f(F.u.ray, Math.max(pw * 1.75, Math.min(W, Ht) * .62));
    ['A', 'B'].forEach((k, n) => [0, 1, 2].forEach(c => gF.uniform3fv(F.u[k + c], rvb(M[i + n].fond[c])))); gF.drawArrays(gF.TRIANGLE_STRIP, 0, 4);
  }

  // ---------- boucle ----------
  const POSE = .5;                                                          // durée du flou, en images
  let avant = 0, debut = 0, lent = 0, maxFlou = 12, reduit = 1, rythme = 1 / 60, rappels = 0, instants = 1, visible = true, dernierP = -1, coup = -9;
  const suivre = (o, c, dt, w) => { const x = o.x - c, e = Math.exp(-w * dt), b = (o.v + w * x) * dt; o.x = c + (x + b) * e; o.v = (o.v - w * b) * e; };
  new IntersectionObserver(e => { visible = e[0].isIntersecting; }).observe(hero);
  function image(ms) {
    if (moi !== tour) return; requestAnimationFrame(image);
    if (!visible || document.hidden) { avant = 0; return; }
    if (sale) mesurer();
    const reel = avant ? (ms - avant) / 1000 : 1 / 60, dt = Math.min(reel, .05); avant = ms;
    const p = borne(rail.scrollLeft / larg(), 0, N - 1); if (p !== dernierP) { habiller(p); dernierP = p; }
    if (pretes < noms.size) { fond(0, 0); return; } if (!debut) { if (!M.every(m => tex['vide-' + m.style])) { simple(); return; } debut = ms; hero.classList.add('pret'); }
    const t = (ms - debut) / 1000, ent = calme ? 1 : borne(t / 2.5);
    if (reduit === 1 && reel < .036) rythme += (Math.max(reel, 1 / 60) - rythme) * .05;                                   // 60 images par seconde, ou 30 quand le téléphone économise
    if (reel > rythme * 1.7 && reel < .4 && reduit < 1) maxFlou = Math.max(3, maxFlou - 1);
    if (reel > .04 && reel < .4 && t > 3) { if (++lent > 45) { lent = 0; if (maxDpr > 1.3) { maxDpr = Math.max(1.25, Math.min(maxDpr, dpr) - .5); sale = true; } } } else lent = Math.max(0, lent - .5);
    const a0 = pos.a.x, e0 = pos.e.x; suivre(pos.a, p, dt, calme ? 60 : 24); suivre(pos.e, p, dt, calme ? 60 : 7.2); suivre(taille, format, dt, 9); colorer(borne(pos.a.x, 0, N - 1));
    sourisD = sourisD.map((v, k) => v + (souris[k] - v) * Math.min(1, dt * 4));
    if (!aTouche && !calme && rappels < 3 && t > 3.4 && t - coup > 5.2 && !tire && rail.scrollLeft < 2) { coup = t; rappels++; indice(); }
    ecran = [W, Ht, Math.max(900, pw * 3.6)];
    const i = borne(Math.floor(pos.a.x), 0, N - 2); fond(i, borne(pos.a.x - i));
    // flou de mouvement : plusieurs instants de la même image, additionnés
    const vit = Math.max(Math.abs(pos.a.x - a0), Math.abs(pos.e.x - e0) * .8) * ecart * POSE, n = calme ? 1 : Math.round(borne(vit / 2.4, 1, maxFlou));
    instants = n; reduit = n > 1 && vit > 9 ? .6 : 1; const lw = Math.round(cC.width * reduit), lh = Math.round(cC.height * reduit), hasard = Math.random();
    const vers = (c, w = lw, h = lh) => { gl.bindFramebuffer(gl.FRAMEBUFFER, c); gl.viewport(0, 0, w, h); }, over = () => gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.enable(gl.BLEND); gl.clearColor(0, 0, 0, 0);
    if (n < 2) { vers(null); gl.clear(gl.COLOR_BUFFER_BIT); over(); scene(pos.a.x, pos.e.x, pos.a.x, pos.e.x, pos.a.v, t, ent); return; }
    const inst = (x0, x1, q) => x0 + (x1 - x0) * (1 - q * POSE); vers(cible[1].f); gl.clear(gl.COLOR_BUFFER_BIT);
    for (let s = 0; s < n; s++) {
      const q0 = (s + hasard) / n, q1 = q0 + 1 / n; vers(cible[0].f); gl.clear(gl.COLOR_BUFFER_BIT); over();
      scene(inst(a0, pos.a.x, q1), inst(e0, pos.e.x, q1), inst(a0, pos.a.x, q0), inst(e0, pos.e.x, q0), pos.a.v, t, ent);
      vers(cible[1].f); gl.blendFunc(gl.ONE, gl.ONE); imagesUI(); plein(cible[0].t, 1 / n);
    }
    vers(null, cC.width, cC.height); gl.clear(gl.COLOR_BUFFER_BIT); gl.blendFunc(gl.ONE, gl.ZERO); imagesUI(); plein(cible[1].t, 1);
  }
  const plein = (t, a) => quad(t, [0, 0, 0], [W, 0, 0], [0, -Ht, 0], 4, a, reduit);
  function indice() {                                                       // petit mouvement qui montre qu'on peut glisser
    const d0 = performance.now(); rail.style.scrollSnapType = 'none';
    const pas = m => { const q = (m - d0) / 1150; if (q >= 1 || aTouche) { if (!aTouche) rail.scrollLeft = 0; rail.style.scrollSnapType = ''; return; } rail.scrollLeft = larg() * .13 * Math.sin(Math.PI * doux(q)); requestAnimationFrame(pas); };
    requestAnimationFrame(pas);
  }
  requestAnimationFrame(image);
}

habiller(0);
if (gl && gF) fetch('ciels.json').then(r => r.json()).then(ciels => {
  demarrer(ciels);
  // le téléphone peut couper la 3D en arrière-plan : on refait tout au retour, ou on passe à l'affiche à plat
  const coupee = () => gl.isContextLost() || gF.isContextLost(), attendre = () => { if (document.hidden) setTimeout(attendre, 1000); else setTimeout(() => { if (coupee()) simple(); }, 2500); };
  for (const c of [cF, cC]) {
    c.addEventListener('webglcontextlost', e => { e.preventDefault(); tour++; attendre(); });
    c.addEventListener('webglcontextrestored', () => { if (!coupee() && !hero.classList.contains('simple')) demarrer(ciels); });
  }
}).catch(e => { console.error(e); simple(); }); else simple();
function simple() {                                                          // sans WebGL : affiche à plat, même carrousel
  if (hero.classList.contains('simple')) return; tour++; hero.classList.add('simple'); [cF, cC].forEach(c => c.remove());
  const f = () => { const p = borne(rail.scrollLeft / larg(), 0, N - 1), i = Math.min(N - 2, Math.floor(p)); habiller(p); ELEMENTS.forEach(o => o.f = .5); colorer(p); hero.style.backgroundColor = css(mel(rvb(M[i].fond[1]), rvb(M[i + 1].fond[1]), doux((p - i) * 2 - .5))); };
  f(); rail.addEventListener('scroll', f, { passive: true }); addEventListener('resize', f);
}
}
