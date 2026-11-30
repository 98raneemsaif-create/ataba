import { test, expect } from '@playwright/test';
import { populatedApi } from './api-fixtures';

for (const language of ['en', 'ar']) {
 test(`sidebar section navigation preserves evidence: ${language}`, async ({ page }) => {
  await populatedApi(page);
  await page.goto('/demo/overview?run=test-run-2#quality');
  await expect(page.locator('#quality')).toBeFocused();
  if(language === 'ar') await page.getByRole('button', { name: 'العربية', exact: true }).click();
  const destinations = [['overview','Overview','نظرة عامة'],['generation','Generate Data','توليد البيانات'],['quality','Quality Evaluation','تقييم الجودة'],['decisions','Release Decisions','قرارات الإصدار'],['explorer','Data Explorer','مستكشف البيانات'],['evidence','Audit & Evidence','التدقيق والأدلة'],['roadmap','Roadmap','خارطة الطريق']] as const;
  const clickSection = async (id: string, en: string, ar: string) => {
   const menu = page.getByRole('button', { name: /Open navigation|فتح التنقل/ });
   if(await menu.isVisible()) await menu.click();
   const link=page.locator('.sidebar').getByRole('link',{name:language === 'ar' ? ar : en,exact:true,includeHidden:true});
   await link.click();
   await expect(page).toHaveURL(new RegExp(`run=test-run-2#${id}$`));
   await expect(link).toHaveAttribute('aria-current','location');
   await expect(page.locator(`#${id}`)).toBeFocused();
   const top = await page.locator(`#${id}`).evaluate(el=>el.getBoundingClientRect().top);
   const headerBottom = await page.locator('.dashboard-topbar').evaluate(el=>el.getBoundingClientRect().bottom);
   expect(top).toBeGreaterThanOrEqual(headerBottom);
   expect(top).toBeLessThan(page.viewportSize()!.height - 40);
  };
  for(const role of ['Viewer','Reviewer','Editor']) {
   const switcher=page.locator('.mobile-roles:visible, .desktop-roles:visible');
   const labels={Viewer:'المشاهد',Reviewer:'المراجع',Editor:'المحرّر'};
   await switcher.getByRole('button',{name:language === 'ar' ? labels[role as keyof typeof labels] : role,exact:true}).click();
   for(const [id,en,ar] of destinations) {
    await clickSection(id,en,ar);
    await expect(page.locator('.decision-banner')).toContainText('REVIEW_REQUIRED');
    await expect(page.locator('#run-select')).toHaveValue('test-run-2');
   }
  }
  await clickSection('explorer','Data Explorer','مستكشف البيانات');
  await expect(page.locator('.table-preview tbody tr')).toHaveCount(10);
  await page.locator('.pagination button').last().click();
  await expect(page.locator('.table-preview tbody tr')).toHaveCount(2);
  await clickSection('evidence','Audit & Evidence','التدقيق والأدلة');
  await page.goBack();
  await expect(page.locator('#explorer')).toBeFocused();
  await expect(page.locator('.table-preview tbody tr')).toHaveCount(2);
  await page.goForward();
  await expect(page.locator('#evidence')).toBeFocused();
  await page.reload();
  await expect(page.locator('#evidence')).toBeFocused();
  await expect(page.locator('#run-select')).toHaveValue('test-run-2');
  await expect(page.locator('.evidence-hashes')).toContainText('candidate-test');
  await expect(page.locator('.sidebar nav a')).toHaveCount(7);
  await expect(page.locator('.sidebar nav button')).toHaveCount(0);
  await expect(page.locator('.sidebar button.planned:enabled')).toHaveCount(0);
  await expect(page.locator('.sidebar')).not.toContainText('غير متاح');
  await clickSection('generation','Generate Data','توليد البيانات');
  await page.locator('.schema-demo button').nth(1).click();
  await expect(page.locator('.generation-output h3')).toContainText('orders');
  await expect(page.locator('.generation-output')).toContainText('test-run-2');
  for(let i=0;i<3;i++) await page.locator('.generation-demo .pagination button').last().click();
  await expect(page.locator('.guided-explanation .eyebrow')).toContainText('4 / 4');
  await expect(page.locator('.generation-demo .pagination button').last()).toBeDisabled();
  await clickSection('roadmap','Roadmap','خارطة الطريق');
  await expect(page.locator('.roadmap-grid article')).toHaveCount(4);
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
 });
}
