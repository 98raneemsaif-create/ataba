import { test, expect } from '@playwright/test';
import { emptyApi } from './api-fixtures';
test.beforeEach(async ({ page }) => { await emptyApi(page); });

for (const language of ['en', 'ar'] as const) {
  test(`visual polish: ${language} artwork, reduced motion and empty states`, async ({ page }, testInfo) => {
    await page.goto('/');
    if (language === 'ar') await page.getByRole('button', { name: 'العربية', exact: true }).click();
    const artwork = page.locator('.threshold-flow');
    await expect(artwork).toHaveAttribute('aria-hidden', 'true');
    await expect(artwork).toHaveAttribute('focusable', 'false');
    await expect(artwork).toHaveCSS('pointer-events', 'none');
    await expect(page.locator('.flow-particle').first()).toHaveCSS('animation-duration', '6s');
    await expect(page.locator('.pipeline-node')).toHaveCount(4);
    await expect(page.locator('.node-status')).toHaveCount(0);
    await expect(page.locator('.pipeline-note')).toContainText(language === 'ar' ? 'مسار توضيحي' : 'Conceptual workflow');
    const layoutBefore = await page.locator('.entry-card').boundingBox();
    await page.locator('.flow-particle').evaluateAll(nodes => nodes.forEach(node => node.getAnimations().forEach(animation => { animation.pause(); animation.currentTime = 2500; })));
    expect(await page.locator('.entry-card').boundingBox()).toEqual(layoutBefore);
    const artBox = await artwork.boundingBox();
    const formBox = await page.locator('.entry-card').boundingBox();
    expect(artBox && formBox && (artBox.x + artBox.width <= formBox.x || formBox.x + formBox.width <= artBox.x || artBox.y + artBox.height <= formBox.y)).toBeTruthy();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
    await page.screenshot({ path: testInfo.outputPath(`polish-welcome-${language}.png`), fullPage: true });
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await expect(page.locator('.flow-particle').first()).toHaveCSS('animation-name', 'none');
    await page.locator('#display-name').focus();
    await page.keyboard.press('Tab');
    await expect(page.locator('.role-card:has(:focus-visible)')).toHaveCSS('outline-style', 'solid');
    await page.screenshot({ path: testInfo.outputPath(`polish-reduced-motion-${language}.png`), fullPage: true });
    await page.locator('button[type="submit"]').click();
    await expect(page.locator('.metric')).toHaveCount(5);
    await expect(page.locator('.metrics-heading')).toContainText(language === 'ar' ? 'لم تُحمّل بيانات' : 'No data loaded');
    await expect(page.locator('.workflow-step')).toHaveCount(5);
    await expect(page.locator('body')).not.toContainText('APPROVED');
    await page.screenshot({ path: testInfo.outputPath(`polish-overview-${language}.png`), fullPage: true });
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  });
}
