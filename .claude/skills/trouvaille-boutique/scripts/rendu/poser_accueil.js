// Pose la nouvelle section d'accueil (copie du thème) sur le HTML réel de la page en ligne.
// Même code que sections/hero.liquid avec les réglages de accueil-index.json ; sert seulement au rendu, rien n'est envoyé.
const {lire}=require('./commun.js');
const idx=JSON.parse(lire('accueil-index.json').replace(/^\s*\/\*[\s\S]*?\*\//,''));
const h=idx.sections.hero_jVaWmY,s=h.settings,b=h.blocks;
module.exports=(html,{carre,mobile,ratioMobile})=>{
 const a0=html.indexOf('<div',html.indexOf('__hero_jVaWmY" class="shopify-section')),a1=html.indexOf('</section>',a0);
 const vieux=html.slice(a0,a1),id=vieux.match(/id="Hero-([^"]+)"/)[1],classe=vieux.match(/button--[A-Za-z0-9]+__button_H9gpTf/)[0];
 const V=(src,t)=>`<video playsinline="playsinline" autoplay="autoplay" loop="loop" muted="muted" preload="metadata" class="hero__media" data-testid="${t}"><source src="${src}" type="video/mp4"></video>`;
 const css=(h.custom_css||[]).join('\n').replace(/(@media[^{]+\{)|([^{}]+)(\{[^{}]*\})/g,(m,mq,sel,corps)=>mq?mq:`#shopify-section-${id} ${sel.trim()}${corps}`);
 const T=(t,k,tag)=>`<${tag} class=" spacing-style text-block ${k} " style="--color:#F6EEE3;--color-rgb:246 238 227;--width:fit-content;--max-width:var(--max-width--body-normal);">${t}</${tag}>`;
 // styles du snippet « overlay », que la page en ligne ne charge pas encore
 const voile='.overlay{position:absolute;inset:0;z-index:var(--overlay-layer);pointer-events:none}.overlay--gradient{background:linear-gradient(var(--overlay-direction),var(--overlay-color),var(--overlay-color--end))}';
 const neuf=`<style>${voile}#shopify-section-${id} .hero{background-color:${s.background_color}}\n${css}</style>
<div id="Hero-${id}" class="hero color-custom-${id}" style="--blur-opacity:.75;--hero-min-height:${s.section_height==='full-screen'?'100svh':'var(--section-height-'+s.section_height+')'};">
 <div class="hero__container spacing-style section section--full-width" style="--padding-block-start:max(20px, calc(var(--spacing-scale) * ${s['padding-block-start']}px));--padding-block-end:max(20px, calc(var(--spacing-scale) * ${s['padding-block-end']}px));">
  <div class="hero__media-grid" style="--hero-media-count:2;--hero-media-count-mobile:1;--hero-media-aspect-ratio:1.125;">
   <div class="overlay overlay--${s.overlay_style}" style="--overlay-layer:var(--layer-flat);--overlay-color:${s.overlay_color};--overlay-color--end:rgb(24 13 7 / 0);--overlay-direction:${s.gradient_direction};"></div>
   <div class="hero__media-wrapper hero__media-wrapper--desktop"><img src="/cdn/shop/files/accueil-ciel-brun.jpg?width=1600" width="1800" height="1600" alt="" class="hero__media" fetchpriority="high"></div>
   <div class="hero__media-wrapper hero__media-wrapper--mobile" style="--hero-video-aspect-ratio:${ratioMobile||0.6667};">${V(mobile,'hero-mobile-video-1')}</div>
   <div class="hero__media-wrapper hero__media-wrapper--desktop" style="--hero-video-aspect-ratio:1.0;">${V(carre,'hero-desktop-video-2')}</div>
  </div>
  <div class="hero__content-wrapper layout-panel-flex layout-panel-flex--column mobile-column section-content-wrapper ${s.section_width}" style="--flex-direction:column;--flex-wrap:nowrap;--flex-wrap-mobile:wrap;--gap:${s.gap}px;--horizontal-alignment:${s.horizontal_alignment_flex_direction_column};--vertical-alignment:${s.vertical_alignment_flex_direction_column};--vertical-alignment-mobile:${s.vertical_alignment_flex_direction_column};">
   ${T(b.text_YLPk4p.settings.text,'h2','div')}
   ${T(b.hero_sous_titre.settings.text,'paragraph rte','rte-formatter')}
   <a href="/products/carte-du-ciel-personnalisee" class="size-style button ${classe}" style="--size-style-width:fit-content;--size-style-height:;--size-style-width-mobile:fit-content;--size-style-width-mobile-min:fit-content;">${b.button_H9gpTf.settings.label}</a>
  </div>
 </div>
</div>`;
 // les deux textes de livraison corrigés dans la copie
 const vus=[],cherche=o=>{for(const [k,x] of Object.entries(o.blocks||{})){if(['reassurance_livraison_detail','faq_q_1_texte'].includes(k))vus.push([k,x.settings.text]);cherche(x)}};Object.values(idx.sections).forEach(cherche);
 let sortie=html.slice(0,a0)+neuf+html.slice(a1);const avant={reassurance_livraison_detail:/<p>Expédition sous 1 à 3 jours ouvrés, puis livraison[^<]*<\/p>/,faq_q_1_texte:/<p>Votre commande est préparée sous 1 à 3 jours[^<]*<\/p>/};
 for(const [k,t] of vus){if(!avant[k].test(sortie))throw new Error('texte non trouvé '+k);sortie=sortie.replace(avant[k],t)}
 return sortie;
};
