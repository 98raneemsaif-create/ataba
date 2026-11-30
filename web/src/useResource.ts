import { useEffect, useState } from 'react';
import { ApiError, get } from './api';

type Resource<T> = { key: string | null; status: 'idle' | 'loading' | 'success' | 'error'; data?: T; error?: ApiError };
export function useResource<T>(path: string | null, guard: (value: unknown) => value is T) {
 const [revision, setRevision] = useState(0);
 const [state, setState] = useState<Resource<T>>({ key: path, status: path ? 'loading' : 'idle' });
 useEffect(() => {
  if (!path) { setState({ key: path, status: 'idle' }); return; }
  const controller = new AbortController();
  let active = true;
  setState({ key: path, status: 'loading' });
  const timeout = window.setTimeout(() => {
   if (active) { active = false; controller.abort(); setState({ key: path, status: 'error', error: new ApiError('network') }); }
  }, 12000);
  get(path, guard, controller.signal).then(data => {
   if (active) setState({ key: path, status: 'success', data });
  }).catch(error => {
   if (active && !controller.signal.aborted) setState({ key: path, status: 'error', error: error instanceof ApiError ? error : new ApiError('network') });
  }).finally(() => window.clearTimeout(timeout));
  return () => { active = false; window.clearTimeout(timeout); controller.abort(); };
 }, [path, guard, revision]);
 // Hide old content during the render preceding effect cleanup on selection changes.
 return { ...(state.key === path ? state : { key: path, status: path ? 'loading' as const : 'idle' as const }), retry: () => setRevision(v => v + 1) };
}
