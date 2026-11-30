import { test, expect } from '@playwright/test';
import { emptyApi, health, populatedApi, run } from './api-fixtures';

for (const language of ['en','ar']) {
 test(`integration: ${language} run selection, decisions, policy and tables`, async ({page}, testInfo) => {
  await populatedApi(page);
  await page.goto('/');
  await page.locator('#display-name').fill('Integration Visitor');
  await page.locator('input[value="reviewer"]').check();
  if(language==='ar') await page.getByRole('button',{name:'العربية',exact:true}).click();
  await page.locator('button[type="submit"]').click();
  await expect(page.locator('.connection-status')).toContainText(language==='ar'?'متصل':'Connected');
  await expect(page.locator('.profile')).toContainText('Integration Visitor');
  await expect(page.locator('.run-catalog h2')).toContainText('4');
  for(let i=0;i<4;i++) {
   await page.locator('#run-select').selectOption(`test-run-${i}`);
   await expect(page.locator('.decision-banner')).toContainText(run(i).decision);
   await expect(page.locator('.decision-reasons')).toContainText(`Persisted reason ${i}`);
   await expect(page.locator('.run-metadata')).toContainText(`test-evaluation-${i}`);
  }
  await expect(page.locator('.metric-value').nth(2)).toContainText('—');
  await expect(page.locator('.evidence-checks')).toContainText('ERROR');
  await expect(page.locator('.policy-panel')).toContainText('0.8');
  await expect(page.locator('.policy-panel')).toContainText('false');
  await expect(page.locator('.privacy-note')).toContainText('DCR');
  await expect(page.locator('.table-preview tbody tr')).toHaveCount(10);
  await expect(page.locator('.table-preview')).toContainText('<script>unsafe()</script>');
  await expect(page.locator('.table-preview script')).toHaveCount(0);
  await page.locator('.pagination button').last().click();
  await expect(page.locator('.table-preview tbody tr')).toHaveCount(2);
  await page.locator('#run-select').selectOption('test-run-2');
  await expect(page.locator('.table-preview tbody tr')).toHaveCount(10);
  expect(await page.evaluate(()=>document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await page.screenshot({path:testInfo.outputPath(`integrated-${language}.png`),fullPage:true});
  await page.reload();
  await expect(page.locator('.decision-banner')).toContainText('REVIEW_REQUIRED');
 });
}

test('integration: disconnected, retry and empty catalog',async({page})=>{
 await page.route('**/api/**', route=>route.abort());
 await page.goto('/');
 await expect(page.getByRole('heading',{name:'ATABA',exact:true})).toBeVisible();
 await page.locator('button[type="submit"]').click();
 await expect(page.locator('.connection-panel')).toContainText('Disconnected');
 await expect(page.locator('.metric')).toHaveCount(5);
 await page.unroute('**/api/**'); await emptyApi(page);
 await page.getByRole('button',{name:'Refresh demo data',exact:true}).click();
 await expect(page.locator('.connection-status')).toContainText('Connected');
 await expect(page.locator('.run-catalog')).toContainText('No demo runs available');
 await expect(page.locator('.decision-banner')).toHaveCount(0);
});

test('integration: invalid data and HTTP failures are not decisions',async({page})=>{
 await emptyApi(page);
 await page.route('**/api/demo/runs',route=>route.fulfill({json:{total:1,runs:'invalid'}}));
 await page.goto('/demo/overview');
 await expect(page.locator('.run-catalog')).toContainText('invalid data');
 await page.unroute('**/api/demo/runs');
 await page.route('**/api/demo/runs',route=>route.fulfill({status:500,json:{detail:'private path must not render'}}));
 await page.locator('.run-catalog').getByRole('button',{name:'Retry',exact:true}).click();
 await expect(page.locator('.run-catalog')).toContainText('request failed');
 await expect(page.locator('body')).not.toContainText('private path');
 await expect(page.locator('.decision-banner')).toHaveCount(0);
});

test('integration: unknown run and missing table remain unavailable',async({page})=>{
 await populatedApi(page);
 await page.goto('/demo/overview?run=not-allowed');
 await expect(page.locator('.data-overview')).toContainText('Run or table unavailable');
 await page.locator('#run-select').selectOption('test-run-0');
 await expect(page.locator('.decision-banner')).toContainText('APPROVED');
 await expect(page.locator('.table-preview tbody tr')).toHaveCount(10);
 await page.route('**/tables/**',route=>route.fulfill({status:404,json:{detail:'Not found'}}));
 await page.locator('.pagination button').last().click();
 await expect(page.locator('.table-preview')).toContainText('Run or table unavailable');
 await expect(page.locator('.table-preview tbody')).toHaveCount(0);
});

test('integration: empty tables and no schema',async({page})=>{
 await populatedApi(page);
 await page.route('**/tables/**',route=>route.fulfill({json:{run_id:'test-run-0',table_name:'customers',total_rows:0,limit:10,offset:0,columns:['customer_id'],column_types:{customer_id:'string'},rows:[]}}));
 await page.goto('/demo/overview');
 await expect(page.locator('.table-preview')).toContainText('No rows on this page');
 await page.route('**/api/demo/runs/test-run-1',route=>route.fulfill({json:{...run(1),schemas:[]}}));
 await page.locator('#run-select').selectOption('test-run-1');
 await expect(page.locator('.table-preview')).toContainText('No table schema available');
});

test('integration: stale detail cannot overwrite a newer selection',async({page})=>{
 await populatedApi(page);
 await page.route('**/api/demo/runs/test-run-1',async route=>{ await new Promise(resolve=>setTimeout(resolve,600)); await route.fulfill({json:run(1)}).catch(()=>{}); });
 await page.goto('/demo/overview');
 await expect(page.locator('.decision-banner')).toContainText('APPROVED');
 await page.locator('#run-select').selectOption('test-run-1');
 await page.locator('#run-select').selectOption('test-run-2');
 await expect(page.locator('.decision-banner')).toContainText('REVIEW_REQUIRED');
 await page.waitForTimeout(800);
 await expect(page.locator('.decision-banner')).toContainText('REVIEW_REQUIRED');
 await expect(page.locator('.decision-banner')).not.toContainText('REJECTED');
});

test('integration: policy failure does not hide run evidence',async({page})=>{
 await populatedApi(page);
 await page.route('**/api/demo/policy',route=>route.fulfill({status:500,json:{}}));
 await page.goto('/demo/overview');
 await expect(page.locator('.policy-panel')).toContainText('request failed');
 await expect(page.locator('.decision-banner')).toContainText('APPROVED');
});

// Ensure fixtures cannot silently become runtime application fallback data.
test('integration: health rejects unsafe mode',async({page})=>{
 await emptyApi(page);
 await page.route('**/api/health',route=>route.fulfill({json:{...health,read_only:false}}));
 await page.goto('/demo/overview');
 await expect(page.locator('.connection-panel')).toContainText('invalid data');
 await expect(page.locator('.connection-status')).toHaveCount(0);
});
