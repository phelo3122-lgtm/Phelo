// Rend les logos de Trouvaille (logo.html) et la bannière d'accueil (banniere.html) avec Playwright.
// Usage : node boutique/marque/rendu.js   (les PNG sont écrits à côté de ce fichier)
const path = require('path');
const {chromium} = require('playwright');
(async () => {
  const ici = __dirname;
  const b = await chromium.launch();
  const p = await b.newPage({viewport: {width: 1300, height: 2000}, deviceScaleFactor: 1});
  await p.goto('file://' + path.join(ici, 'logo.html'));
  await p.evaluate(() => document.fonts.ready);
  if (!(await p.evaluate(() => document.fonts.check('700 150px PoppinsLocal')))) throw new Error('Police Poppins non chargée');
  await p.locator('#brun').screenshot({path: path.join(ici, 'trouvaille-logo-brun.png'), omitBackground: true});
  await p.locator('#creme').screenshot({path: path.join(ici, 'trouvaille-logo-creme.png'), omitBackground: true});
  await p.locator('#carre').screenshot({path: path.join(ici, 'trouvaille-carre-brun.png')});
  // bannière de l'accueil (2000×1200), utilisée par la section « hero » de la page d'accueil
  const p2 = await b.newPage({viewport: {width: 2000, height: 1200}, deviceScaleFactor: 1});
  await p2.goto('file://' + path.join(ici, 'banniere.html'));
  await p2.locator('#b').screenshot({path: path.join(ici, 'banniere-trouvaille-brun.png')});
  await b.close();
})();
