// Rendu de la boutique sans rien publier. Dossier de travail (hors du dépôt) : export RENDU=<dossier>
//   apercu.txt          champ onlineStorePreviewUrl d'un produit (admin.py) : adresse privée, jamais dans le dépôt
//   accueil-index.json  templates/index.json de la copie (accueil_film.py)
//   videos.json         {"carre": "https://cdn.shopify.com/….mp4", "mobile": "…"} : champ sources des vidéos envoyées
// 1. node commun.js     garde le HTML de l'accueil en ligne et les cookies (deux chargements)
// 2. node page.js telephone|ordinateur [largeur] [hauteur]       mesures et 3 captures
//    node page.js contraste telephone|ordinateur [larg.] [haut.] lisibilité du texte sur toute la boucle
// 3. node anime.js accueil|fiche                                 petit film du parcours client (48 i/s)
const {chromium,devices}=require('playwright');const fs=require('fs'),path=require('path');
const D=process.env.RENDU;if(!D){console.log('Manque : export RENDU=<dossier de travail>');process.exit(1)}
const lire=f=>fs.readFileSync(path.join(D,f),'utf8'),apercu=lire('apercu.txt').trim()+'&country=FR',base=new URL(apercu).origin+'/';
const cache='#PBarNextFrameWrapper,#PBarNextFrame,#preview-bar-iframe,#shopify-pc__banner{display:none!important}';
const reglages=(tel,l,h,d)=>({...(tel?devices['iPhone 14']:{}),viewport:{width:l,height:h},deviceScaleFactor:d,defaultBrowserType:undefined,locale:'fr-FR',timezoneId:'Europe/Paris'});
const erreur=e=>{console.log('ERREUR',String(e).replace(/preview_key=[^&\s]+/g,'preview_key=…').slice(0,600));process.exit(1)};
module.exports={chromium,fs,path,D,lire,apercu,base,cache,reglages,erreur};
if(require.main===module)(async()=>{const b=await chromium.launch(),c=await b.newContext(reglages(true,390,664,1)),p=await c.newPage();
await p.goto(apercu,{waitUntil:'domcontentloaded',timeout:30000});const ck=p.locator('#shopify-pc__banner__btn-decline');await ck.waitFor({timeout:6000}).then(()=>ck.click()).catch(()=>{});
const r=await p.goto(base,{waitUntil:'domcontentloaded',timeout:30000}),h=await r.text();fs.writeFileSync(path.join(D,'accueil-en-ligne.html'),h);await c.storageState({path:path.join(D,'etat.json')});console.log(r.status(),h.length,'caractères');await b.close()})().catch(erreur);
