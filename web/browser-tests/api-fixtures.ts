import type { Page } from '@playwright/test';
export const health = { status: 'ok', project: 'ATABA', tagline_ar: 'عَتَبة', tagline_en: 'When data passes release criteria.', version: '0.2.1', mode: 'public_demo_readonly', read_only: true, cloud_calls_allowed: false, sdv_execution_allowed: false };
export const policy = { policy_id: 'synthetic-release', policy_version: '1.0.0', policy_hash: 'policy-test', quality: { min_fidelity_per_table: .8 }, privacy: { max_exact_match_rate: .01, critical_exact_match_rate: .2, dcr_enabled: false }, integrity: { max_foreign_key_violations: 0, max_constraint_violations: 0, max_duplicate_primary_keys: 0 }, release: { require_all_checks: true } };
export const emptyCatalog = { total: 0, featured_run_id: '', runs: [], notice: 'Controlled empty API fixture' };
export async function emptyApi(page: Page) {
 await page.route('**/api/**', route => {
  const path = new URL(route.request().url()).pathname;
  return route.fulfill({ json: path === '/api/health' ? health : path === '/api/demo/policy' ? policy : emptyCatalog });
 });
}
export const decisions = ['APPROVED','REJECTED','REVIEW_REQUIRED','ERROR'] as const;
export function run(index = 0) {
 return { run_id: `test-run-${index}`, evaluation_run_id: `test-evaluation-${index}`, decision: decisions[index], reasons: [`Persisted reason ${index}`], lineage_status: 'VERIFIED', reference_parameters: { customers: 12, seed: 2026 }, reference_hash: 'reference-test', candidate_content_hash: 'candidate-test', policy_version: '1.0.0', policy_hash: 'policy-test', generator_version: 'fixture-only', runtime_versions: { sdv: 'test', rdt: 'test' }, row_counts: { customers: 12, orders: 0, order_items: 0, total: 12 }, checks: [
  ...['foreign_key_violations','duplicate_primary_keys','constraint_violations'].map(name => ({ name, kind: 'hard', status: index === 1 ? 'FAIL' : 'PASS', value: index === 1 ? 1 : 0, detail: '' })),
  { name: 'fidelity_per_table', status: index === 3 ? 'ERROR' : 'PASS', kind: 'risk', value: index === 3 ? null : { customers: .9, orders: .85, order_items: index === 2 ? .5 : .9 }, detail: index === 3 ? 'Measurement failed' : '' },
  { name: 'exact_match_rate', status: index === 3 ? 'ERROR' : 'PASS', kind: 'risk', value: index === 3 ? null : 0, detail: '' },
 ], metrics: {}, schemas: [{ table_name: 'customers', primary_key: 'customer_id', columns: ['customer_id','region'], column_types: { customer_id: 'id', region: 'categorical' } }], privacy_disclaimer: 'NO_PRIVACY_CERTIFICATION', data_limitation_note: `Persisted decision: ${decisions[index]}` };
}
export const catalog = { total: 4, featured_run_id: 'test-run-0', notice: 'Controlled synthetic browser fixture, not actual local results.', runs: decisions.map((_,index) => ({ ...run(index), fidelity_per_table: { customers: .9, orders: .85, order_items: .9 }, exact_match_rate: 0, generated_at: `2026-11-${10+index}T00:00:00Z`, is_featured: index === 0, display_title: `Run ${index}` })) };
export async function populatedApi(page: Page) {
 await page.route('**/api/**', route => {
  const url = new URL(route.request().url());
  if (url.pathname === '/api/health') return route.fulfill({json:health});
  if (url.pathname === '/api/demo/policy') return route.fulfill({json:policy});
  if (url.pathname === '/api/demo/runs') return route.fulfill({json:catalog});
  const match = url.pathname.match(/\/runs\/test-run-(\d)(?:\/tables\/([^/]+))?$/);
  if (!match) return route.fulfill({ status:404, json:{detail:'Not found'} });
  if (match[2]) {
   if (match[2] !== 'customers') return route.fulfill({ status:404, json:{detail:'Missing table'} });
   const offset = Number(url.searchParams.get('offset') || 0);
   return route.fulfill({json:{run_id:`test-run-${match[1]}`, table_name:'customers', total_rows:12,limit:10,offset,columns:['customer_id','region'],column_types:{customer_id:'string',region:'string'},rows:Array.from({length:Math.min(10,12-offset)},(_,i)=>({customer_id:`C${offset+i}`,region: i === 0 ? '<script>unsafe()</script>' : 'Riyadh'}))}});
  }
  return route.fulfill({json:run(Number(match[1]))});
 });
}
