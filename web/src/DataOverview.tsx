import { useState } from 'react';
import { useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import { ApiError, guards, TABLES, type Check, type Json, type RunDetail, type TableName } from './api';
import { EmptyState, Icon } from './components';
import { can } from './roles';
import { useDemo } from './state';
import { useResource } from './useResource';
import { GenerationDemo, Roadmap } from './DemoExperience';

const unavailable = '—';
const number = (value: unknown): value is number => typeof value === 'number' && Number.isFinite(value);
function rate(value: unknown) { return number(value) && value >= 0 && value <= 1 ? `${(value * 100).toFixed(1)}%` : unavailable; }
function display(value: Json | undefined) { return value === undefined || value === null ? unavailable : typeof value === 'object' ? JSON.stringify(value) : String(value); }
export function Status({ value }: { value: string }) { return <bdi className={`evidence-status status-${value}`} dir="ltr">{value}</bdi>; }
function Failure({ error, retry }: { error?: ApiError; retry: () => void }) {
 const { t } = useDemo();
 const message = error?.status === 404 ? t('Run or table unavailable. Select another item or retry.', 'التشغيل أو الجدول غير متاح. اختر عنصرًا آخر أو أعد المحاولة.') : error?.kind === 'invalid' ? t('The API returned invalid data. Nothing has been substituted.', 'أعادت الواجهة البرمجية بيانات غير صالحة. لم تُستبدل بقيم افتراضية.') : error?.kind === 'network' || error?.status === 502 || error?.status === 504 ? t('Local API connection unavailable. Start FastAPI and retry.', 'الاتصال بالواجهة البرمجية المحلية غير متاح. شغّل FastAPI وأعد المحاولة.') : t('The API request failed. No results are assumed.', 'فشل الطلب البرمجي. لا تُفترض أي نتائج.');
 return <div className="api-failure" role="alert"><p>{message}</p><button type="button" className="secondary" onClick={retry}>{t('Retry', 'إعادة المحاولة')}</button></div>;
}
function Loading() { const { t } = useDemo(); return <p role="status" className="api-loading">{t('Loading verified demo evidence…', 'جارٍ تحميل أدلة العرض التجريبي…')}</p>; }
function structural(checks: Check[]) {
 const hard = ['foreign_key_violations','duplicate_primary_keys','constraint_violations'].map(name => checks.find(c => c.name === name && c.kind === 'hard'));
 if (hard.some(c => c?.status === 'ERROR')) return 'ERROR';
 if (hard.some(c => c?.status === 'FAIL')) return 'FAIL';
 return hard.every(c => c?.status === 'PASS') ? 'PASS' : unavailable;
}
function Metrics({ run }: { run?: RunDetail }) {
 const { t } = useDemo();
 const fidelity = run?.checks.find(c => c.name === 'fidelity_per_table');
 const values = fidelity?.value && typeof fidelity.value === 'object' && !Array.isArray(fidelity.value) ? Object.values(fidelity.value) : [];
 const fidelityValue = fidelity?.status !== 'ERROR' && values.length === 3 && values.every(v => number(v) && v >= 0 && v <= 1) ? `${Math.min(...values as number[]).toFixed(3)} ${t('minimum', 'الأدنى')}` : unavailable;
 const exact = run?.checks.find(c => c.name === 'exact_match_rate');
 const cards = [
  ['database', t('Records', 'السجلات'), run ? String(run.row_counts.total) : unavailable],
  ['account_tree', t('Structural Integrity', 'التكامل البنيوي'), run ? structural(run.checks) : unavailable],
  ['insights', t('Statistical Fidelity', 'الجودة الإحصائية'), fidelityValue],
  ['fingerprint', t('Exact-Match Indicator', 'مؤشر التطابق التام'), exact?.status === 'PASS' || exact?.status === 'FAIL' ? rate(exact.value) : unavailable],
  ['verified_user', t('Release Decision', 'قرار الإصدار'), run?.decision ?? unavailable],
 ];
 return <section className="metrics-section" aria-labelledby="metrics-heading"><div className="metrics-heading"><h2 id="metrics-heading">{t('Run metrics','مقاييس التشغيل')}</h2><span>{run ? t('Persisted evaluation results', 'نتائج التقييم المحفوظة') : t('No data loaded · Select an available run', 'لم تُحمّل بيانات · اختر تشغيلًا متاحًا')}</span></div><div className="metrics-grid">{cards.map(([icon,label,value]) => <section className="panel metric" key={icon}><div><span className="eyebrow">{label}</span><Icon name={icon}/></div><strong className="metric-value"><bdi dir="ltr">{value}</bdi></strong></section>)}</div></section>;
}
function TablePreview({ run }: { run: RunDetail }) {
 const { t } = useDemo();
 const available = TABLES.filter(name => run.schemas.some(s => s.table_name === name));
 const [table, setTable] = useState<TableName | ''>(available[0] ?? '');
 const [offset, setOffset] = useState(0);
 const resource = useResource(table ? `/demo/runs/${encodeURIComponent(run.run_id)}/tables/${table}?limit=10&offset=${offset}` : null, guards.table);
 const data = resource.data;
 const mismatched = data && (data.run_id !== run.run_id || data.table_name !== table || data.offset !== offset);
 return <section className="panel table-preview section-target" id="explorer" tabIndex={-1} aria-label={t('Synthetic table preview', 'معاينة الجدول الاصطناعي')}><div className="section-heading"><h2><Icon name="table_chart"/>{t('Synthetic table preview', 'معاينة الجدول الاصطناعي')}</h2>{available.length > 0 && <label>{t('Table', 'الجدول')}<select aria-label={t('Table', 'الجدول')} value={table} onChange={e => { setTable(e.target.value as TableName); setOffset(0); }}>{available.map(name => <option key={name} value={name}>{name}</option>)}</select></label>}</div>{!table && <EmptyState icon="table_chart" title={t('No table schema available', 'لا يوجد مخطط جدول متاح')}>{t('No table is assumed to exist without schema evidence.', 'لا يُفترض وجود جدول دون دليل مخطط.')}</EmptyState>}{resource.status === 'loading' && <Loading/>}{resource.status === 'error' && <Failure error={resource.error} retry={resource.retry}/>} {mismatched && <Failure error={new ApiError('invalid')} retry={resource.retry}/>} {data && !mismatched && <><p className="muted small">{t('Synthetic output only · Total rows:', 'مخرجات اصطناعية فقط · إجمالي الصفوف:')} <bdi>{data.total_rows}</bdi></p>{data.rows.length ? <div className="table-scroll" tabIndex={0} role="region" aria-label={t('Preview rows', 'صفوف المعاينة')}><table><thead><tr>{data.columns.map(col => <th key={col}><bdi dir="ltr">{col}</bdi></th>)}</tr></thead><tbody>{data.rows.map((row,i) => <tr key={i}>{data.columns.map(col => <td key={col}><bdi dir="auto">{display(row[col])}</bdi></td>)}</tr>)}</tbody></table></div> : <p className="api-loading">{t('No rows on this page.', 'لا توجد صفوف في هذه الصفحة.')}</p>}<div className="pagination"><button type="button" className="secondary" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - 10))}>{t('Previous', 'السابق')}</button><span><bdi>{data.rows.length ? offset + 1 : 0}–{offset + data.rows.length} / {data.total_rows}</bdi></span><button type="button" className="secondary" disabled={offset + data.rows.length >= data.total_rows || !data.rows.length} onClick={() => setOffset(offset + 10)}>{t('Next', 'التالي')}</button></div></>}</section>;
}
function Evidence({ run }: { run: RunDetail }) {
 const { visitor, t } = useDemo();
 const fidelity = run.checks.find(c => c.name === 'fidelity_per_table');
 const scores = fidelity?.value && typeof fidelity.value === 'object' && !Array.isArray(fidelity.value) ? fidelity.value : {};
 return <>
 <section className="decision-banner section-target" id="decisions" tabIndex={-1} aria-label={t('Selected run decision', 'قرار التشغيل المحدد')}><span className="decision-icon"><Icon name="fact_check"/></span><div><h2><Status value={run.decision}/></h2><p>{t('Persisted policy outcome · Not a published release or privacy certification.', 'نتيجة السياسة المحفوظة · لا تعني إصدارًا منشورًا أو شهادة خصوصية.')}</p>{run.reasons.length ? <ul className="decision-reasons">{run.reasons.map((reason,i) => <li key={i}><bdi dir="auto">{reason}</bdi></li>)}</ul> : <p>{t('No detailed reasons were recorded.', 'لم تُسجّل أسباب تفصيلية.')}</p>}</div></section>
 <div className="analytics-grid"><section className="panel section-target" id="quality" tabIndex={-1}><div className="section-heading"><h2><Icon name="bar_chart"/>{t('Statistical Fidelity by Table', 'الجودة الإحصائية حسب الجدول')}</h2></div><p className="muted small">{t('Measurement status is distinct from passing a policy threshold.', 'حالة القياس تختلف عن استيفاء حد السياسة.')}</p>{TABLES.map(name => <div className="fidelity-row" key={name}><bdi dir="ltr">{name}</bdi><strong><bdi>{fidelity?.status === 'ERROR' ? unavailable : number(scores[name]) ? scores[name].toFixed(3) : unavailable}</bdi></strong></div>)}<p className="muted small">{t('Selected non-key marginal distributions; not downstream utility.', 'توزيعات هامشية مختارة دون المفاتيح؛ لا تقيس منفعة الاستخدام اللاحق.')}</p></section><section className="panel run-metadata section-target" id="evidence" tabIndex={-1}><div className="section-heading"><h2><Icon name="account_tree"/>{t('Schema & Run Metadata', 'المخطط وبيانات التشغيل')}</h2></div><dl>{[[t('Run ID','معرّف التشغيل'),run.run_id],[t('Evaluation ID','معرّف التقييم'),run.evaluation_run_id],[t('Recorded policy version','نسخة السياسة المسجّلة'),run.policy_version],[t('Generator','المولّد'),run.generator_version],[t('Lineage','سلسلة المصدر'),run.lineage_status]].map(([label,value]) => <div key={label}><dt>{label}</dt><dd><bdi dir="ltr">{value || unavailable}</bdi></dd></div>)}</dl>{run.schemas.map(schema => <p className="schema-row" key={schema.table_name}><bdi dir="ltr">{schema.table_name} · PK: {schema.primary_key || unavailable} · {run.row_counts[schema.table_name as TableName] ?? unavailable}</bdi></p>)}</section></div>
 <section className="panel privacy-note"><h2>{t('Risk interpretation','تفسير المخاطر')}</h2><p>{t('Behavioral exact match compares ID-free customer profiles, not row-by-row duplication. It can miss near-copies.', 'يقارن التطابق السلوكي ملفات العملاء دون المعرّفات، وليس تكرار الصفوف مباشرة. وقد لا يكتشف النسخ المتقاربة.')}</p><p>{t('DCR, holdout calibration, membership inference and TSTR were not evaluated by this demo measurement workflow. No guaranteed anonymity or privacy certification.', 'لم يُقيّم مسار القياس التجريبي DCR أو معايرة العينة المستبعدة أو استدلال العضوية أو TSTR. لا يوجد ضمان لإخفاء الهوية أو شهادة خصوصية.')}</p></section>
 {can(visitor.role, 'evidence') ? <section className="panel evidence-checks"><div className="section-heading"><h2><Icon name="troubleshoot"/>{t('Evaluation checks', 'فحوص التقييم')}</h2><span className="muted small">{t('Read-only', 'للقراءة فقط')}</span></div>{run.checks.length ? <div className="table-scroll" tabIndex={0} role="region" aria-label={t('Check evidence', 'أدلة الفحوص')}><table><thead><tr>{[t('Check','الفحص'),t('Kind','النوع'),t('Measurement status','حالة القياس'),t('Value','القيمة'),t('Detail','التفصيل')].map(label => <th key={label}>{label}</th>)}</tr></thead><tbody>{run.checks.map(check => <tr key={check.name}><td><bdi dir="ltr">{check.name}</bdi></td><td>{check.kind}</td><td><Status value={check.status}/></td><td><bdi dir="ltr">{display(check.value)}</bdi></td><td><bdi dir="auto">{check.detail || unavailable}</bdi></td></tr>)}</tbody></table></div> : <p>{t('No check evidence recorded.', 'لم تُسجّل أدلة فحوص.')}</p>}<dl className="evidence-hashes">{[[t('Reference hash','بصمة المرجع'),run.reference_hash],[t('Candidate hash','بصمة المرشح'),run.candidate_content_hash],[t('Recorded policy hash','بصمة السياسة المسجّلة'),run.policy_hash]].map(([label,value]) => <div key={label}><dt>{label}</dt><dd><bdi dir="ltr">{value || unavailable}</bdi></dd></div>)}</dl><p className="muted small">{run.data_limitation_note}</p></section> : <p className="role-description">{t('Switch to Reviewer to inspect detailed checks and evidence hashes. Roles are simulated, not backend authorization.', 'انتقل إلى المراجع لفحص التفاصيل والبصمات. الأدوار تجريبية وليست صلاحيات للخادم.')}</p>}
 <TablePreview key={run.run_id} run={run}/>
 </>;
}
export function DataOverview() {
 const { t } = useDemo();
 const [params] = useSearchParams();
 const location = useLocation();
 const navigate = useNavigate();
 const health = useResource('/health', guards.health);
 const catalog = useResource('/demo/runs', guards.catalog);
 const policy = useResource('/demo/policy', guards.policy);
 const runs = catalog.data?.runs ?? [];
 const latest = [...runs].filter(r => r.generated_at && Number.isFinite(Date.parse(r.generated_at))).sort((a,b) => Date.parse(b.generated_at!) - Date.parse(a.generated_at!))[0];
 const requested = params.get('run');
 const selected = requested ?? (runs.find(r => r.run_id === catalog.data?.featured_run_id)?.run_id || latest?.run_id || runs[0]?.run_id || '');
 const detail = useResource(catalog.status === 'success' && selected ? `/demo/runs/${encodeURIComponent(selected)}` : null, guards.detail);
 const run = detail.data?.run_id === selected ? detail.data : undefined;
 const selectedSummary = runs.find(r => r.run_id === selected);
 const retryAll = () => { health.retry(); catalog.retry(); policy.retry(); detail.retry(); };
 return <div className="data-overview" data-run-id={run?.run_id}>
 <section className="panel connection-panel" aria-label={t('Backend connection', 'اتصال الخادم')}><div className="section-heading"><h2><Icon name="dns"/>{t('Backend connection','اتصال الخادم')}</h2><button type="button" className="secondary" onClick={retryAll}>{t('Refresh demo data','تحديث بيانات العرض')}</button></div>{health.status === 'loading' && <Loading/>}{health.status === 'error' && <><span className="evidence-status status-ERROR">{t('Disconnected / Error','غير متصل / خطأ')}</span><Failure error={health.error} retry={retryAll}/></>}{health.data && <p role="status" className="connection-status">{t('Connected · Read-only local API','متصل · واجهة محلية للقراءة فقط')} · <bdi>{health.data.version}</bdi></p>}<p className="muted small">{t('Public demo personas are simulated. No generation, approvals or publishing are performed.', 'شخصيات العرض العام تجريبية. لا يُنفّذ توليد أو اعتماد أو نشر.')}</p></section>
 <section className="panel run-catalog section-target" id="run-catalog" tabIndex={-1} aria-label={t('Demo runs','التشغيلات التجريبية')}><div className="section-heading"><h2><Icon name="dataset"/>{t('Demo runs','التشغيلات التجريبية')}{catalog.data && <bdi> · {catalog.data.total}</bdi>}</h2></div>{catalog.status === 'loading' && <Loading/>}{catalog.status === 'error' && <Failure error={catalog.error} retry={catalog.retry}/>} {catalog.data && !runs.length && <EmptyState icon="dataset" title={t('No demo runs available','لا توجد تشغيلات تجريبية متاحة')}>{t('The API is reachable, but no allowed run artifacts are available. No example results are substituted.', 'الواجهة البرمجية متاحة، لكن لا توجد أدلة تشغيل مسموحة متاحة. لن تُعرض نتائج افتراضية.')}</EmptyState>}{runs.length > 0 && <><label htmlFor="run-select">{t('Select run','اختر التشغيل')}</label><select id="run-select" value={runs.some(r => r.run_id === selected) ? selected : ''} onChange={event => navigate({ search: new URLSearchParams({ run: event.target.value }).toString(), hash: location.hash })}><option value="" disabled>{t('Select an available run','اختر تشغيلًا متاحًا')}</option>{runs.map(r => <option key={r.run_id} value={r.run_id}>{r.run_id} · {r.decision}</option>)}</select><p className="run-latest muted small">{t('Latest available run:','أحدث تشغيل متاح:')} <bdi dir="ltr">{latest?.run_id ?? unavailable}</bdi></p>{selectedSummary?.generated_at && <p className="muted small">{t('Run timestamp:','وقت التشغيل:')} <bdi dir="ltr">{selectedSummary.generated_at}</bdi></p>}<p className="muted small">{catalog.data?.notice}</p></>}</section>
 {detail.status === 'loading' && <Loading/>}{detail.status === 'error' && <Failure error={detail.error} retry={detail.retry}/>} {detail.data && !run && <Failure error={new ApiError('invalid')} retry={detail.retry}/>}
 <GenerationDemo run={run}/><Metrics run={run}/>{run && <Evidence key={run.run_id} run={run}/>}
 <section className="panel policy-panel" aria-label={t('Current demo policy', 'سياسة العرض الحالية')}><div className="section-heading"><h2><Icon name="policy"/>{t('Current demo policy', 'سياسة العرض الحالية')}</h2><span className="muted small">{t('Read-only','للقراءة فقط')}</span></div>{policy.status === 'loading' && <Loading/>}{policy.status === 'error' && <Failure error={policy.error} retry={policy.retry}/>} {policy.data && <><p><bdi dir="ltr">{policy.data.policy_id} · {policy.data.policy_version}</bdi></p><p className="muted small">{t('This is the current policy. Historical run evidence retains its recorded policy hash/version; no reevaluation occurs here.', 'هذه السياسة الحالية. تحتفظ أدلة التشغيل التاريخية بنسختها وبصمتها المسجّلة؛ لا يُعاد التقييم هنا.')}</p>{run && run.policy_hash !== policy.data.policy_hash && <p className="policy-mismatch">{t('Selected run used a different policy hash.', 'استخدم التشغيل المحدد بصمة سياسة مختلفة.')}</p>}<dl className="policy-fields">{[
 [t('Minimum fidelity per table','أدنى جودة لكل جدول'),policy.data.quality.min_fidelity_per_table],
 [t('Maximum behavioral exact-match rate','أقصى معدل تطابق سلوكي'),policy.data.privacy.max_exact_match_rate],
 [t('Critical behavioral exact-match rate','معدل التطابق السلوكي الحرج'),policy.data.privacy.critical_exact_match_rate],
 [t('DCR enabled in current policy','تفعيل DCR في السياسة الحالية'),policy.data.privacy.dcr_enabled],
 [t('Maximum foreign-key violations','أقصى مخالفات المفاتيح الخارجية'),policy.data.integrity.max_foreign_key_violations],
 [t('Maximum duplicate primary keys','أقصى تكرار للمفاتيح الأساسية'),policy.data.integrity.max_duplicate_primary_keys],
 [t('Maximum constraint violations','أقصى مخالفات القيود'),policy.data.integrity.max_constraint_violations],
 [t('Require all checks','اشتراط جميع الفحوص'),policy.data.release.require_all_checks],
 ].map(([label,value]) => <div key={String(label)}><dt>{String(label)}</dt><dd><bdi dir="ltr">{display(value)}</bdi></dd></div>)}</dl><p className="hash-value"><bdi dir="ltr">{policy.data.policy_hash}</bdi></p></>}</section>
 <Roadmap/></div>;
}
