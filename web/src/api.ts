// Contracts mirror gate.api.models. All values are checked before presentation.
export type Decision = 'APPROVED' | 'REJECTED' | 'REVIEW_REQUIRED' | 'ERROR';
export type Json = null | boolean | number | string | Json[] | { [key: string]: Json };
export type Counts = { customers: number; orders: number; order_items: number; total: number };
export type Health = { status: string; project: string; tagline_ar: string; tagline_en: string; version: string; mode: string; read_only: boolean; cloud_calls_allowed: boolean; sdv_execution_allowed: boolean };
export type RunSummary = { run_id: string; decision: Decision; lineage_status: string; reasons: string[]; row_counts: Counts; reference_parameters: Record<string, Json>; fidelity_per_table: Record<string, number | null>; exact_match_rate: number | null; generated_at: string | null; is_featured: boolean; display_title: string };
export type Catalog = { total: number; featured_run_id: string; runs: RunSummary[]; notice: string };
export type Check = { name: string; status: string; kind: string; value: Json; detail: string };
export type Schema = { table_name: string; primary_key: string; columns: string[]; column_types: Record<string, string> };
export type RunDetail = { run_id: string; evaluation_run_id: string; decision: Decision; reasons: string[]; lineage_status: string; reference_parameters: Record<string, Json>; reference_hash: string; candidate_content_hash: string; policy_version: string; policy_hash: string; generator_version: string; runtime_versions: Record<string, string>; checks: Check[]; metrics: Record<string, Json>; row_counts: Counts; schemas: Schema[]; privacy_disclaimer: string; data_limitation_note: string };
export type Policy = { policy_id: string; policy_version: string; policy_hash: string; quality: Record<string, Json>; privacy: Record<string, Json>; integrity: Record<string, Json>; release: Record<string, Json> };
export type TableData = { run_id: string; table_name: string; total_rows: number; limit: number; offset: number; columns: string[]; column_types: Record<string, string>; rows: Record<string, Json>[] };
export const TABLES = ['customers', 'orders', 'order_items'] as const;
export type TableName = typeof TABLES[number];
const decisions: string[] = ['APPROVED', 'REJECTED', 'REVIEW_REQUIRED', 'ERROR'];
type Guard<T> = (value: unknown) => value is T;
const obj = (v: unknown): v is Record<string, unknown> => typeof v === 'object' && v !== null && !Array.isArray(v);
const str = (v: unknown): v is string => typeof v === 'string';
const num = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v);
const count = (v: unknown) => num(v) && Number.isInteger(v) && v >= 0;
const rate = (v: unknown) => v === null || num(v) && v >= 0 && v <= 1;
const strings = (v: unknown): v is string[] => Array.isArray(v) && v.every(str);
const mapStrings = (v: unknown) => obj(v) && Object.values(v).every(str);
const json = (v: unknown): boolean => v === null || str(v) || typeof v === 'boolean' || num(v) || (Array.isArray(v) ? v.every(json) : obj(v) && Object.values(v).every(json));
const record = (v: unknown) => obj(v) && Object.values(v).every(json);
const counts = (v: unknown) => obj(v) && ['customers', 'orders', 'order_items', 'total'].every(k => count(v[k])) && v.total === Number(v.customers) + Number(v.orders) + Number(v.order_items);
const decision = (v: unknown) => str(v) && decisions.includes(v);
const summary = (v: unknown) => obj(v) && str(v.run_id) && decision(v.decision) && str(v.lineage_status) && strings(v.reasons) && counts(v.row_counts) && record(v.reference_parameters) && obj(v.fidelity_per_table) && Object.values(v.fidelity_per_table).every(rate) && rate(v.exact_match_rate) && (v.generated_at === null || str(v.generated_at)) && typeof v.is_featured === 'boolean' && str(v.display_title);
export const guards = {
 health: ((v: unknown) => obj(v) && v.status === 'ok' && ['project', 'tagline_ar', 'tagline_en', 'version', 'mode'].every(k => str(v[k])) && v.read_only === true && v.cloud_calls_allowed === false && v.sdv_execution_allowed === false) as Guard<Health>,
 catalog: ((v: unknown) => obj(v) && count(v.total) && str(v.featured_run_id) && str(v.notice) && Array.isArray(v.runs) && v.runs.every(summary) && v.total === v.runs.length && new Set(v.runs.map(r => r.run_id)).size === v.runs.length) as Guard<Catalog>,
 detail: ((v: unknown) => obj(v) && ['run_id','evaluation_run_id','lineage_status','reference_hash','candidate_content_hash','policy_version','policy_hash','generator_version','privacy_disclaimer','data_limitation_note'].every(k => str(v[k])) && decision(v.decision) && strings(v.reasons) && counts(v.row_counts) && record(v.reference_parameters) && mapStrings(v.runtime_versions) && record(v.metrics) && Array.isArray(v.checks) && v.checks.every(c => obj(c) && ['name','status','kind','detail'].every(k => str(c[k])) && json(c.value)) && Array.isArray(v.schemas) && v.schemas.every(s => obj(s) && str(s.table_name) && str(s.primary_key) && strings(s.columns) && mapStrings(s.column_types))) as Guard<RunDetail>,
 policy: ((v: unknown) => obj(v) && ['policy_id','policy_version','policy_hash'].every(k => str(v[k])) && ['quality','privacy','integrity','release'].every(k => record(v[k]))) as Guard<Policy>,
 table: ((v: unknown) => obj(v) && str(v.run_id) && str(v.table_name) && TABLES.includes(v.table_name as TableName) && count(v.total_rows) && count(v.offset) && count(v.limit) && Number(v.limit) >= 1 && Number(v.limit) <= 100 && strings(v.columns) && mapStrings(v.column_types) && Array.isArray(v.rows) && v.rows.every(record) && v.rows.length <= Number(v.limit)) as Guard<TableData>,
};
export class ApiError extends Error {
 constructor(public kind: 'network' | 'http' | 'invalid', public status?: number) { super(kind); }
}
// Same-origin in development: Vite proxies /api to FastAPI. No credentials/config secrets.
export const API_ROOT = '/api';
export async function get<T>(path: string, validate: Guard<T>, signal: AbortSignal): Promise<T> {
 let response: Response;
 try { response = await fetch(API_ROOT + path, { method: 'GET', signal, credentials: 'omit', headers: { Accept: 'application/json' } }); }
 catch (error) { if (signal.aborted) throw error; throw new ApiError('network'); }
 if (!response.ok) throw new ApiError('http', response.status);
 let value: unknown;
 try { value = await response.json(); } catch { throw new ApiError('invalid'); }
 if (!validate(value)) throw new ApiError('invalid');
 return value;
}
