import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import { isPublicRole, type Language, type PublicRole } from './roles';
const KEY = 'ataba.public-demo.v1';
type Visitor = { name: string; role: PublicRole; language: Language };
function restore(): Visitor {
  try {
    const saved = JSON.parse(sessionStorage.getItem(KEY) || '{}');
    return { name: typeof saved.name === 'string' ? saved.name.slice(0, 60) : 'Demo Visitor', role: isPublicRole(saved.role) ? saved.role : 'viewer', language: saved.language === 'ar' ? 'ar' : 'en' };
  } catch { return { name: 'Demo Visitor', role: 'viewer', language: 'en' }; }
}
const Context = createContext<{ visitor: Visitor; setName: (name: string) => void; setRole: (role: PublicRole) => void; setLanguage: (language: Language) => void; t: (en: string, ar: string) => string } | null>(null);
export function DemoProvider({ children }: { children: ReactNode }) {
  const [visitor, setVisitor] = useState(restore);
  useEffect(() => {
    document.documentElement.lang = visitor.language;
    document.documentElement.dir = visitor.language === 'ar' ? 'rtl' : 'ltr';
    try { sessionStorage.setItem(KEY, JSON.stringify(visitor)); } catch { /* Session state still works without storage. */ }
  }, [visitor]);
  return <Context.Provider value={{ visitor, setName: name => setVisitor(v => ({ ...v, name: name.trim().slice(0, 60) || 'Demo Visitor' })), setRole: role => { if (isPublicRole(role)) setVisitor(v => ({ ...v, role })); }, setLanguage: language => setVisitor(v => ({ ...v, language })), t: (en, ar) => visitor.language === 'ar' ? ar : en }}>{children}</Context.Provider>;
}
export function useDemo() { const context = useContext(Context); if (!context) throw new Error('DemoProvider required'); return context; }
