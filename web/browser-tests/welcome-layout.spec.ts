import { test, expect } from '@playwright/test';

for (const language of ['en', 'ar'] as const) {
  test(`Welcome actions fit desktop viewports: ${language}`, async ({ page }, testInfo) => {
    // Each configured project checks its own size, then the three desktop targets.
    const configuredViewport = page.viewportSize()!;
    const viewports = [configuredViewport, { width: 1440, height: 900 }, { width: 1366, height: 768 }, { width: 1280, height: 800 }];
    for (const viewport of viewports) {
      await page.setViewportSize(viewport);
      await page.goto('/');
      if (language === 'ar') await page.getByRole('button', { name: 'العربية', exact: true }).click();
      await page.evaluate(() => document.fonts.ready);
      const measurements = await page.evaluate(() => {
        const button = document.querySelector('.enter-button')!.getBoundingClientRect();
        const shortcut = document.querySelector('.viewer-shortcut')!.getBoundingClientRect();
        const card = document.querySelector('.entry-card')!;
        return { top: button.top, bottom: button.bottom, height: button.height, secondaryBottom: shortcut.bottom, secondaryHeight: shortcut.height, scrollY, overflow: document.documentElement.scrollWidth > innerWidth, cardOverflow: getComputedStyle(card).overflowY };
      });
      expect(measurements.scrollY).toBe(0);
      expect(measurements.overflow).toBe(false);
      expect(measurements.height).toBeGreaterThanOrEqual(44);
      expect(measurements.secondaryHeight).toBeGreaterThanOrEqual(44);
      expect(['auto', 'scroll']).not.toContain(measurements.cardOverflow);
      if (viewport.width > 900) {
        expect(measurements.top).toBeGreaterThanOrEqual(0);
        expect(measurements.bottom).toBeLessThanOrEqual(viewport.height);
        expect(measurements.secondaryBottom).toBeLessThanOrEqual(viewport.height);
      }
      await page.locator('.viewer-shortcut').scrollIntoViewIfNeeded();
      await expect(page.locator('.viewer-shortcut')).toBeInViewport();
      await page.evaluate(() => window.scrollTo(0, 0));
      await page.screenshot({ path: testInfo.outputPath(`welcome-${language}-${viewport.width}x${viewport.height}.png`), fullPage: true });
    }
  });
}
