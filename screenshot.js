const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto('http://127.0.0.1:8899/index.html', { waitUntil: 'networkidle' });
  await page.screenshot({ path: 'landing-fullpage.png', fullPage: true });
  await browser.close();
  console.log('Screenshot saved to landing-fullpage.png');
})();
