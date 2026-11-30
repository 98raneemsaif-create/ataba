import { useEffect } from 'react';
import { useLocation } from 'react-router-dom';

// React Router preserves the mounted dashboard; wait for async evidence before
// moving focus. Hash/history changes navigate without refetching or resetting tables.
export function SectionNavigation() {
 const location = useLocation();
 useEffect(() => {
  const id = location.hash.slice(1);
  if (!['overview', 'generation', 'quality', 'decisions', 'explorer', 'evidence', 'roadmap', 'run-catalog'].includes(id)) return;
  const requested = new URLSearchParams(location.search).get('run');
  const reach = () => {
   const target = document.getElementById(id);
   const loaded = document.querySelector<HTMLElement>('.data-overview')?.dataset.runId;
   if (!target || !['overview', 'generation', 'roadmap', 'run-catalog'].includes(id) && (!loaded || requested && requested !== loaded)) return false;
   target.focus({ preventScroll: true });
   target.scrollIntoView({ block: 'start', behavior: 'instant' });
   return true;
  };
  if (reach()) return;
  const observer = new MutationObserver(() => { if (reach()) observer.disconnect(); });
  observer.observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['data-run-id'] });
  return () => observer.disconnect();
 }, [location.key, location.hash, location.search]);
 return null;
}
