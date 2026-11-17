export type Language = 'en' | 'ar';
export type PublicRole = 'viewer' | 'reviewer' | 'editor';
export type Capability = 'summaries' | 'previews' | 'evidence' | 'workflow' | 'admin';
export const roles = {
  viewer: { label: { en: 'Viewer', ar: 'المشاهد' }, icon: 'visibility', description: { en: 'Read-only summaries and permitted previews.', ar: 'ملخصات للقراءة فقط ومعاينات مسموحة.' }, permissions: ['summaries', 'previews'] },
  reviewer: { label: { en: 'Reviewer', ar: 'المراجع' }, icon: 'fact_check', description: { en: 'Inspect evaluations, decisions, and evidence. Read-only.', ar: 'فحص التقييمات والقرارات والأدلة للقراءة فقط.' }, permissions: ['summaries', 'previews', 'evidence'] },
  editor: { label: { en: 'Editor', ar: 'المحرّر' }, icon: 'tune', description: { en: 'Interactive previews of generation and evaluation workflows.', ar: 'معاينات تفاعلية لمسارات التوليد والتقييم.' }, permissions: ['summaries', 'previews', 'evidence', 'workflow'] },
  owner: { label: { en: 'Owner', ar: 'المالك' }, icon: 'lock', description: { en: 'Reserved administration. Unavailable in Public Demo.', ar: 'إدارة محجوزة. غير متاح في العرض العام.' }, permissions: ['admin'] },
} satisfies Record<string, { label: Record<Language, string>; icon: string; description: Record<Language, string>; permissions: Capability[] }>;
export const publicRoles: PublicRole[] = ['viewer', 'reviewer', 'editor'];
export function isPublicRole(value: unknown): value is PublicRole { return publicRoles.includes(value as PublicRole); }
export function can(role: PublicRole, capability: Capability) { return (roles[role].permissions as readonly string[]).includes(capability); }
