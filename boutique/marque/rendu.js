// Rend les 3 logos de Trouvaille depuis logo.html (Playwright).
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
  await b.close();
})();
