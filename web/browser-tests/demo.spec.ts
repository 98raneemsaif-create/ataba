import { test, expect } from '@playwright/test';
import { emptyApi } from './api-fixtures';
test.beforeEach(async ({ page }) => { await emptyApi(page); });

for (const language of ['en', 'ar'] as const) {
  for (const role of ['viewer', 'reviewer', 'editor'] as const) {
    test(`${language}: ${role} entry, state, permissions and navigation`, async ({ page }, testInfo) => {
      const errors: string[] = [];
      page.on('pageerror', error => errors.push(error.message));
      const apiRequests: string[] = [];
      page.on('request', request => { if (request.resourceType() === 'fetch' || request.resourceType() === 'xhr') apiRequests.push(request.method() + ' ' + new URL(request.url()).pathname); });
      await page.goto('/');
      await page.locator('#display-name').fill('Test Visitor');
      await page.locator(`input[value="${role}"]`).check();
      if (language === 'ar') await page.getByRole('button', { name: 'العربية', exact: true }).click();
      await expect(page.locator('html')).toHaveAttribute('dir', language === 'ar' ? 'rtl' : 'ltr');
      await expect(page.locator('input[value="owner"]')).toHaveCount(0);
      await expect(page.locator(`input[value="${role}"]`)).toBeChecked();
      await expect(page.locator('body')).not.toContainText('APPROVED');
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
      await page.screenshot({ path: testInfo.outputPath(`welcome-${language}-${role}.png`), fullPage: true });
      await page.locator('button[type="submit"]').click();
      await expect(page).toHaveURL('/demo/overview');
      await expect(page.locator('.profile')).toContainText('Test Visitor');
      await expect(page.getByRole('button', { name: /Explore workflow preview|استكشاف معاينة المسار/ })).toHaveCount(role === 'editor' ? 1 : 0);
      await page.getByRole('button', { name: /View Permissions Matrix|عرض مصفوفة الصلاحيات/ }).click();
      await expect(page.locator('.permissions')).toBeVisible();
      await page.screenshot({ path: testInfo.outputPath(`overview-${language}-${role}.png`), fullPage: true });
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
      if (role === 'editor') {
        await page.getByRole('button', { name: /Explore workflow preview|استكشاف معاينة المسار/ }).click();
        await expect(page.getByRole('dialog')).toBeVisible();
        await page.getByRole('dialog').locator('select').selectOption({ index: 1 });
        await page.getByRole('dialog').locator('input').first().fill('250');
        await page.keyboard.press('Escape');
        await expect(page.getByRole('dialog')).toHaveCount(0);
      }
      await page.getByRole('button', { name: language === 'ar' ? 'English' : 'العربية', exact: true }).click();
      await expect(page.locator('.role-banner')).toContainText(role === 'viewer' ? /Viewer|المشاهد/ : role === 'reviewer' ? /Reviewer|المراجع/ : /Editor|المحرّر/);
      await page.reload();
      await expect(page.locator('.profile')).toContainText('Test Visitor');
      const switcher = page.locator('.mobile-roles:visible, .desktop-roles:visible');
      await switcher.getByRole('button', { name: /Reviewer|المراجع/, exact: true }).click();
      await expect(page.locator('.role-banner')).toContainText(/Reviewer|المراجع/);
      await expect(page.locator('.nav-item.planned:enabled')).toHaveCount(0);
      const back = page.getByRole('link', { name: /Back to Welcome|العودة للترحيب/ });
      const menuButton = page.getByRole('button', { name: /Open navigation|فتح التنقل/ });
      if (await menuButton.isVisible()) await menuButton.click();
      if (await back.isVisible()) await back.click();
      else await page.locator('.sidebar .brand').click();
      await expect(page).toHaveURL('/');
      await expect(page.locator('#display-name')).toHaveValue('Test Visitor');
      await expect(page.locator('input[value="reviewer"]')).toBeChecked();
      await page.getByRole('button', { name: /Explore as Viewer|استكشف كمشاهد/ }).click();
      await expect(page.locator('.role-banner')).toContainText(/Viewer|المشاهد/);
      expect(errors).toEqual([]);
      expect(apiRequests.every(request => /^GET \/api\/(health|demo\/(runs|policy))$/.test(request))).toBe(true);
    });
  }
}

test('default visitor, direct route, tampered Owner and unknown route', async ({ page }) => {
  await page.goto('/');
  await page.locator('#display-name').fill('   ');
  await page.locator('button[type="submit"]').click();
  await expect(page.locator('.profile')).toContainText('Demo Visitor');
  await page.evaluate(() => sessionStorage.setItem('ataba.public-demo.v1', JSON.stringify({ name: 'Saved', role: 'owner', language: 'ar' })));
  await page.reload();
  await expect(page.locator('.role-banner')).toContainText('المشاهد');
  await expect(page.getByRole('button', { name: /Owner|المالك/ })).toHaveCount(0);
  await page.goto('/missing');
  await expect(page.getByRole('link', { name: 'الانتقال إلى النظرة العامة' })).toBeVisible();
});
